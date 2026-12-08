import inspect

import psycopg
import redis
from authlib.integrations.base_client.errors import OAuthError
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.core.constants import settings
from src.core.database import get_db
from src.core.log import get_logger
from src.core.oauth_provider import OAuthProvider
from src.core.oauth_utility import (
    github_oauth,
    google_oauth,
    validate_github_claims,
    validate_google_claims,
)
from src.core.session_utility import (
    SESSION_COOKIE_NAME,
    authenticate_user,
    clear_session_cookie,
    require_trusted_origin,
    set_session_cookie,
)
from src.interface.auth_service import AbstractAuthService
from src.interface.data_service import AbstractDataService
from src.models.user import User
from src.repository.auth_repo import AuthRepository
from src.repository.data_repo import DataRepository
from src.services.auth_service import AuthService
from src.services.cache_service import RedisChatCacheService
from src.services.data_service import DataService

auth = APIRouter()
logger = get_logger(__name__)


def get_auth_service(
    db: Session = Depends(get_db),
) -> AbstractAuthService:
    return AuthService(repo=AuthRepository(session=db))


def get_account_data_service() -> AbstractDataService:
    return DataService(repo=DataRepository())


def get_account_cache_service() -> RedisChatCacheService:
    return RedisChatCacheService()


@auth.get("/auth/identities")
def get_auth_identities(
    current_user: User = Depends(authenticate_user),
    auth_service: AbstractAuthService = Depends(get_auth_service),
) -> dict[str, list[str]]:
    """Return sign-in methods linked to the authenticated QueryBooks account."""
    return {
        "linked_providers": [
            provider.value
            for provider in auth_service.get_linked_oauth_providers(current_user.id)
        ],
    }


@auth.delete(
    "/user/account",
    status_code=status.HTTP_204_NO_CONTENT,
    name="delete_user_account",
)
@auth.delete("/auth/account", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    request: Request,
    current_user: User = Depends(authenticate_user),
    auth_service: AbstractAuthService = Depends(get_auth_service),
    data_service: AbstractDataService = Depends(get_account_data_service),
    cache_service: RedisChatCacheService = Depends(get_account_cache_service),
):
    """Delete the authenticated user's account and all associated data."""
    require_trusted_origin(request)
    try:
        cache_service.delete_user_cache(user_id=current_user.id)
        data_service.delete_user_embeddings(user_id=current_user.id)
        auth_service.delete_user_account(user_id=current_user.id)
    except (
        psycopg.Error,
        redis.exceptions.RedisError,
        SQLAlchemyError,
        ConnectionError,
    ) as error:
        logger.exception("Failed to delete account for user_id=%s", current_user.id)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Could not delete all account data. The account may still exist; "
                "please retry or contact support."
            ),
        ) from error

    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_session_cookie(response)
    return response


async def begin_oauth(
    request: Request,
    oauth_client,
    redirect_uri: str,
    provider: OAuthProvider,
    current_user: User | None = None,
):
    if oauth_client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{provider.value.title()} OAuth is not configured",
        )
    if current_user is not None:
        request.session["oauth_link_user_id"] = current_user.id
        request.session["oauth_link_provider"] = provider.value

    response = await oauth_client.authorize_redirect(request, redirect_uri)
    authorization_url = response.headers.get("location")
    if authorization_url:
        return (
            {"authorization_url": authorization_url}
            if current_user is not None
            else response
        )

    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Could not start {provider.value.title()} OAuth",
    )


async def oauth_callback(
    request: Request,
    auth_service: AbstractAuthService,
    oauth_client,
    provider: OAuthProvider,
    claim_validator,
):
    if oauth_client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"{provider.value.title()} OAuth is not configured",
        )
    try:
        token = await oauth_client.authorize_access_token(request)
    except OAuthError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{provider.value.title()} sign-in was cancelled or could not be verified",
        ) from error

    claims = claim_validator(token)
    if inspect.isawaitable(claims):
        claims = await claims
    subject, email, name = claims

    link_user_id = request.session.pop("oauth_link_user_id", None)
    link_provider = request.session.pop("oauth_link_provider", None)
    if link_user_id is not None:
        if link_provider not in (None, provider.value):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The OAuth linking request is for a different provider",
            )
        auth_service.link_oauth_identity(provider, link_user_id, subject)
        return RedirectResponse(
            url=f"{settings.FE_URL.rstrip('/')}/library",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    user = auth_service.get_or_create_oauth_user(provider, subject, email, name)
    session_token, lifetime = auth_service.create_user_session(user.id)
    response = RedirectResponse(
        url=f"{settings.FE_URL.rstrip('/')}/library",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    set_session_cookie(response, session_token, lifetime)
    return response


@auth.get("/auth/google/login", name="google_login")
async def google_login(request: Request):
    """Begin the Google OIDC authorization-code flow."""
    return await begin_oauth(
        request, google_oauth, settings.GOOGLE_REDIRECT_URI, OAuthProvider.GOOGLE
    )


@auth.post("/auth/google/link")
async def begin_google_link(
    request: Request,
    current_user: User = Depends(authenticate_user),
):
    """Begin explicit Google identity linking for an authenticated user."""
    return await begin_oauth(
        request,
        google_oauth,
        settings.GOOGLE_REDIRECT_URI,
        OAuthProvider.GOOGLE,
        current_user,
    )


@auth.get("/auth/google/callback", name="google_callback")
async def google_callback(
    request: Request,
    auth_service: AbstractAuthService = Depends(get_auth_service),
):
    """Validate Google's response and establish or link a QueryBooks identity."""
    return await oauth_callback(
        request,
        auth_service,
        google_oauth,
        OAuthProvider.GOOGLE,
        validate_google_claims,
    )


@auth.get("/auth/github/login", name="github_login")
async def github_login(request: Request):
    """Begin the GitHub OAuth authorization flow."""
    return await begin_oauth(
        request, github_oauth, settings.GITHUB_REDIRECT_URI, OAuthProvider.GITHUB
    )


@auth.post("/auth/github/link")
async def begin_github_link(
    request: Request,
    current_user: User = Depends(authenticate_user),
):
    """Begin explicit GitHub identity linking for an authenticated user."""
    return await begin_oauth(
        request,
        github_oauth,
        settings.GITHUB_REDIRECT_URI,
        OAuthProvider.GITHUB,
        current_user,
    )


@auth.get("/auth/github/callback", name="github_callback")
async def github_callback(
    request: Request,
    auth_service: AbstractAuthService = Depends(get_auth_service),
):
    """Validate GitHub's response and establish or link a QueryBooks identity."""
    return await oauth_callback(
        request,
        auth_service,
        github_oauth,
        OAuthProvider.GITHUB,
        validate_github_claims,
    )


@auth.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    auth_service: AbstractAuthService = Depends(get_auth_service),
):
    """Revoke the current cookie session and remove its browser cookie."""
    session_token = request.cookies.get(SESSION_COOKIE_NAME)
    if session_token:
        require_trusted_origin(request)
        auth_service.revoke_user_session(session_token)

    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_session_cookie(response)
    return response
