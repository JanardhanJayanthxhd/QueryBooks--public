from abc import ABC, abstractmethod

from src.models.user import User
from src.schema.user import UserCreate, UserLogin


class AbstractUserService(ABC):
    """Abstract base class for user authentication and management.

    Handles high-level business logic such as registration and secure login.
    """

    @abstractmethod
    def login_user(self, user: UserLogin) -> None:
        """Authenticate a user using their email and password.

        Args:
            user (UserLogin): The user login credentials.
        """
        pass

    @abstractmethod
    def register_user(self, user: UserCreate) -> User:
        """Register a new user account.

        Args:
            user (UserCreate): The registration payload with the user's details.

        Returns:
            User: The newly created User entity.
        """
        pass
