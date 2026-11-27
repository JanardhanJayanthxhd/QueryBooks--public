from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.core.constants import ResponseType
from src.core.database import get_db
from src.core.jwt import create_access_token
from src.core.jwt_utility import authenticate_user_from_token
from src.core.log import get_logger
from src.exceptions.base import BaseAppException
from src.exceptions.user import UserLoginException, UserRegistrationException
from src.interface.user_service import AbstractUserService
from src.models.user import User
from src.repository.user_repo import UserRepository
from src.schema.response import APIResponse
from src.schema.user import UserCreate, UserLogin, UserResponse
from src.services.user_service import UserService

user = APIRouter()
logger = get_logger(__name__)


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    """Dependency provider for the UserService.

    Args:
        db (Session, optional): The SQLAlchemy database session. Defaults to Depends(get_db).

    Returns:
        UserService: An instantiated service capable of handling user logic.
    """
    return UserService(repo=UserRepository(session=db))


@user.post("/user/register", response_model=APIResponse)
def register_user(
    user_create: UserCreate,
    user_service: AbstractUserService = Depends(get_user_service),
):
    """Endpoint for creating a new user account.

    Args:
        user_create (UserCreate): The payload containing user registration details.
        user_service (AbstractUserService, optional): Injected user service layer. Defaults to Depends(get_user_service).

    Returns:
        APIResponse: Standardized response indicating success and returning the created user details.

    Raises:
        BaseAppException: If registration fails due to a known application error.
        UserRegistrationException: If an unexpected server error happens.
    """
    try:
        created_user = user_service.register_user(user=user_create)
        token = create_access_token(
            data={"email": created_user.email, "id": created_user.id}
        )
        return APIResponse(
            response=ResponseType.SUCCESS,
            message={
                "result": "Successfully added user to database",
                "user details": UserResponse(
                    name=created_user.name, email=created_user.email
                ),
                "token": token,
            },
        )
    except BaseAppException:
        raise
    except Exception as e:
        message = f"Error occured: {e}"
        logger.error(message)
        raise UserRegistrationException() from e


@user.post("/user/login", response_model=APIResponse)
def login_user(
    user_login: UserLogin,
    user_service: AbstractUserService = Depends(get_user_service),
):
    """Endpoint to authenticate a user and generate a JWT."""
    try:
        user = user_service.login_user(user=user_login)
        token = create_access_token(
            data={"email": user.email, "id": user.id}, expires_delta=None
        )
        logger.debug(f"JWT TOKEN: {token}")
        return APIResponse(
            response=ResponseType.SUCCESS,
            message={
                "token": token,
                "user details": UserResponse(name=user.name, email=user.email),
            },
        )
    except HTTPException:
        raise
    except BaseAppException:
        raise
    except Exception as e:
        message = f"Error occured: {e}"
        logger.error(message)
        raise UserLoginException() from e


@user.get("/user/me", response_model=APIResponse)
def get_me(current_user: User = Depends(authenticate_user_from_token)):
    """Return current user's name and email."""
    return APIResponse(
        response=ResponseType.SUCCESS,
        message=UserResponse(
            name=current_user.name, email=current_user.email
        ).model_dump(),
    )
