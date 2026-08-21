from abc import ABC, abstractmethod

from src.schema.user import UserCreate


class AbstractUserRepo(ABC):
    """Abstract base class for user database operations.

    Provides the contract for creating and managing user entities in the persistent store.
    """

    @abstractmethod
    def create_user(self, user: UserCreate):
        """Create a new user in the database.

        Args:
            user (UserCreate): The user creation payload containing name, email, and password.

        Returns:
            User: The created database user entity.
        """
        pass
