from collections.abc import Mapping

import httpx
from authlib.integrations.starlette_client import OAuth
from fastapi import HTTPException, status

from src.core.constants import settings
from src.core.oauth_provider import OAuthProvider

oauth = OAuth()
oauth.register(
    name=OAuthProvider.GOOGLE.value,
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_id=settings.GOOGLE_CLIENT_ID,
    client_secret=settings.GOOGLE_CLIENT_SECRET,
    client_kwargs={"scope": "openid email profile"},
)
google_oauth = oauth.create_client(OAuthProvider.GOOGLE.value)
if google_oauth is None:
    raise RuntimeError("Could not initialize the Google OAuth client")

github_oauth = None
if settings.GITHUB_CLIENT_ID and settings.GITHUB_CLIENT_SECRET:
    oauth.register(
        name=OAuthProvider.GITHUB.value,
        authorize_url="https://github.com/login/oauth/authorize",
        access_token_url="https://github.com/login/oauth/access_token",
        api_base_url="https://api.github.com/",
        client_id=settings.GITHUB_CLIENT_ID,
        client_secret=settings.GITHUB_CLIENT_SECRET,
        client_kwargs={"scope": "read:user user:email"},
    )
    github_oauth = oauth.create_client(OAuthProvider.GITHUB.value)
    if github_oauth is None:
        raise RuntimeError("Could not initialize the GitHub OAuth client")


def validate_google_claims(token: Mapping[str, object]) -> tuple[str, str, str]:
    userinfo = token.get("userinfo")
    if not isinstance(userinfo, Mapping):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google did not return a valid identity",
        )

    subject = userinfo.get("sub")
    email = userinfo.get("email")
    name = userinfo.get("name")
    if (
        not isinstance(subject, str)
        or not subject
        or not isinstance(email, str)
        or not email
        or userinfo.get("email_verified") is not True
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account must have a verified email address",
        )

    return subject, email.strip().lower(), name.strip() if isinstance(name, str) else ""


async def validate_github_claims(token: Mapping[str, object]) -> tuple[str, str, str]:
    access_token = token.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="GitHub did not return a valid access token",
        )

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {access_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    async with httpx.AsyncClient(
        base_url="https://api.github.com/", headers=headers
    ) as client:
        try:
            user_response = await client.get("user")
            emails_response = await client.get("user/emails")
            user_response.raise_for_status()
            emails_response.raise_for_status()
        except httpx.HTTPError as error:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Could not verify the GitHub account",
            ) from error

    user = user_response.json()
    emails = emails_response.json()
    if not isinstance(user, Mapping):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="GitHub did not return a valid identity",
        )

    github_id = user.get("id")
    if not isinstance(github_id, int):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="GitHub did not return a valid account identifier",
        )

    verified_email = next(
        (
            entry.get("email")
            for entry in emails
            if isinstance(entry, Mapping)
            and entry.get("verified") is True
            and entry.get("primary") is True
            and isinstance(entry.get("email"), str)
        ),
        None,
    )
    if not isinstance(verified_email, str) or not verified_email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="GitHub account must have a verified primary email address",
        )

    login = user.get("login")
    name = user.get("name")
    display_name = name if isinstance(name, str) and name.strip() else login
    if not isinstance(display_name, str):
        display_name = ""

    return str(github_id), verified_email.strip().lower(), display_name.strip()
