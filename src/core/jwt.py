from datetime import datetime, timedelta
from typing import Optional

from fastapi import HTTPException, status
from jose import JWTError, jwt
from src.core.constants import settings
from src.core.log import get_logger
from src.schema.token import TokenData

logger = get_logger(__name__)

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Creates a JWT access token encoding the provided payload.

    Args:
        data (dict): Dictionary representing user data (e.g., name, id).
        expires_delta (Optional[timedelta], optional): Custom expiration duration.
            Defaults to None.

    Returns:
        str: The securely encoded JWT string.
    """
    to_encode = data.copy()

    to_encode["exp"] = get_expiration_time(expires_delta=expires_delta)

    logger.info(f"To encode: {to_encode}")
    encode_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, ALGORITHM)
    return encode_jwt


def get_expiration_time(expires_delta: Optional[timedelta]) -> datetime:
    """Calculate the expiration datetime for a JWT token.

    Dates are generated out based on provided deltas or a default interval.

    Args:
        expires_delta (Optional[timedelta]): A customized token validity duration.

    Returns:
        datetime: The calculated timestamp representing token expiry.
    """
    if expires_delta:
        return datetime.now() + expires_delta
    else:
        return datetime.now() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)


def decode_access_token(token: str) -> TokenData:
    """Decode and validate an incoming JWT access token.

    Validates signature integrity against secret key and checks the
    current timestamp against token expiration.

    Args:
        token (str): The raw authorization HTTP bearer token string.

    Returns:
        TokenData: A Pydantic model containing extracted token details (email, id).

    Raises:
        HTTPException: If the token is invalid, tampered with, or expired (401 code).
    """
    try:
        payload: dict = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[ALGORITHM]
        )
        email: str = payload.get("email", "")
        id: str = payload.get("id", "")

        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
            )

        if id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
            )

        return TokenData(email=email, id=id)

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )
