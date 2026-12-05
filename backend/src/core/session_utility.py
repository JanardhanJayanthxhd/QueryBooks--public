import time
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from src.core.constants import settings
from src.core.database import get_db
from src.core.jwt import decode_access_token
from src.core.utility import hash_str
from src.models.auth import UserSession
from src.models.user import User

SESSION_COOKIE_NAME = "querybooks_session"
security = HTTPBearer(auto_error=False)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _user_from_jwt(token: str, db: Session) -> User:
    token_data = decode_access_token(token=token)
    user = db.query(User).filter_by(id=token_data.id).first()
    if not user:
        raise _unauthorized()
    return user


def require_trusted_origin(request: Request) -> None:
    expected = urlsplit(settings.FE_URL)
    expected_origin = f"{expected.scheme}://{expected.netloc}"
    if request.headers.get("origin") != expected_origin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Request origin is not allowed",
        )


def authenticate_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate with a legacy bearer JWT or a server-side session cookie."""
    authorization_header = request.headers.get("authorization")
    if authorization_header is not None:
        if credentials is None:
            raise _unauthorized()
        return _user_from_jwt(credentials.credentials, db)

    raw_session = request.cookies.get(SESSION_COOKIE_NAME)
    if not raw_session:
        raise _unauthorized()

    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        require_trusted_origin(request)

    user_session = (
        db.query(UserSession)
        .filter(
            UserSession.token_hash == hash_str(raw_session),
            UserSession.expires_at > int(time.time()),
        )
        .first()
    )
    if not user_session:
        raise _unauthorized()

    user = db.query(User).filter_by(id=user_session.user_id).first()
    if not user:
        raise _unauthorized()
    return user


def set_session_cookie(response: Response, token: str, lifetime: int) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=lifetime,
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.SESSION_COOKIE_SECURE,
        samesite=settings.SESSION_COOKIE_SAMESITE,
    )
