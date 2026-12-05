from collections.abc import Mapping

from authlib.integrations.starlette_client import OAuth
from fastapi import HTTPException, status

from src.core.constants import settings

GOOGLE_OAUTH_PROVIDER = "google"

oauth = OAuth()
oauth.register(
    name=GOOGLE_OAUTH_PROVIDER,
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_id=settings.GOOGLE_CLIENT_ID,
    client_secret=settings.GOOGLE_CLIENT_SECRET,
    client_kwargs={"scope": "openid email profile"},
)
google_oauth = oauth.create_client(GOOGLE_OAUTH_PROVIDER)
if google_oauth is None:
    raise RuntimeError("Could not initialize the Google OAuth client")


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
