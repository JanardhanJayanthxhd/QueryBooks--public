from src.core.log import get_logger
from src.exceptions.database import ExistingUserException
from src.interface.user_repo import AbstractUserRepo
from src.interface.user_service import AbstractUserService
from src.models.user import User
from src.schema.user import UserCreate, UserLogin

logger = get_logger(__name__)


class UserService(AbstractUserService):
    """Business logic handler for user account operations.

    Orchestrates authentication checks and account creation by delegating
    data storage complexities to the underlying UserRepository.
    """

    def __init__(self, repo: AbstractUserRepo):
        """Initialize the UserService.

        Args:
            repo (AbstractUserRepo): The data access component for User entities.
        """
        self.repo = repo

    def login_user(self, user: UserLogin) -> None:
        """Process a user login attempt.

        Delegates the verification of credentials to the repository layer.

        Args:
            user (UserLogin): The parsed login payload containing email and password.

        Returns:
            User: The authenticated User ORM model if successful.
        """
        logger.info(f"user login: {user}")
        user = self.repo.authenticate_user(user=user)
        return user

    def register_user(self, user: UserCreate) -> User:
        """Process a new user registration attempt.

        Args:
            user (UserCreate): The registration payload containing name, email, and password.

        Returns:
            User: The newly created User ORM object.

        Raises:
            ExistingUserException: If the email address is already registered in the system.
        """
        existing_user = self.repo.fetch_existing_user_by_email(email=user.email)
        if existing_user:
            raise ExistingUserException(
                message=f"User with {user.email} already exists"
            )

        created_user = self.repo.create_user(user=user)
        return created_user
