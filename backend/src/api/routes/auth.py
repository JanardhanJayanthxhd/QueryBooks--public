from authlib.integrations.base_client.errors import OAuthError
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from src.core.constants import settings
from src.core.database import get_db
from src.core.oauth_utility import google_oauth, validate_google_claims
from src.core.session_utility import (
    SESSION_COOKIE_NAME,
    authenticate_user,
    clear_session_cookie,
    require_trusted_origin,
    set_session_cookie,
)
from src.interface.auth_service import AbstractAuthService
from src.models.user import User
from src.repository.auth_repo import AuthRepository
from src.services.auth_service import AuthService

auth = APIRouter()


def get_auth_service(
    db: Session = Depends(get_db),
) -> AbstractAuthService:
    return AuthService(repo=AuthRepository(session=db))


@auth.get("/auth/google/login", name="google_login")
async def google_login(request: Request):
    """Begin the Google OIDC authorization-code flow."""
    return await google_oauth.authorize_redirect(request, settings.GOOGLE_REDIRECT_URI)


@auth.post("/auth/google/link")
async def begin_google_link(
    request: Request,
    current_user: User = Depends(authenticate_user),
):
    """Begin explicit Google identity linking for an authenticated user."""
    request.session["google_link_user_id"] = current_user.id
    response = await google_oauth.authorize_redirect(
        request, settings.GOOGLE_REDIRECT_URI
    )
    authorization_url = response.headers.get("location")
    if not authorization_url:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not start Google account linking",
        )
    return {"authorization_url": authorization_url}


@auth.get("/auth/google/callback", name="google_callback")
async def google_callback(
    request: Request,
    auth_service: AbstractAuthService = Depends(get_auth_service),
):
    """Validate Google's response and establish or link a QueryBooks identity."""
    try:
        token = await google_oauth.authorize_access_token(request)
    except OAuthError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google sign-in was cancelled or could not be verified",
        ) from error

    subject, email, name = validate_google_claims(token)
    link_user_id = request.session.pop("google_link_user_id", None)
    if link_user_id is not None:
        auth_service.link_google_identity(link_user_id, subject)
        return RedirectResponse(
            url=f"{settings.FE_URL.rstrip('/')}/library",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    user = auth_service.get_or_create_google_user(subject, email, name)
    session_token, lifetime = auth_service.create_user_session(user.id)
    response = RedirectResponse(
        url=f"{settings.FE_URL.rstrip('/')}/library",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    set_session_cookie(response, session_token, lifetime)
    return response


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
