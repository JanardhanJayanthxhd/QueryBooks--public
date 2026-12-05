from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.core.jwt import decode_access_token
from src.models.user import User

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


def authenticate_user_from_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    """Authenticate a user from the legacy Authorization bearer-token flow."""
    if credentials is None:
        raise _unauthorized()
    return _user_from_jwt(credentials.credentials, db)
