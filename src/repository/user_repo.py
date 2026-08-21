from typing import Optional

from sqlalchemy.orm import Session
from src.core.utility import hash_password, verify_password
from src.interface.user_repo import AbstractUserRepo
from src.models.user import User
from src.repository.utility import (
    add_commit_refresh_db,
    log_then_raise_unauthorized_error,
)
from src.schema.user import UserCreate, UserLogin


class UserRepository(AbstractUserRepo):
    """Facade for managing core application User persistence workflows.

    Coordinates querying properties like email mapping and handles secure token
    validation prior to returning active users from the database.
    """

    def __init__(self, session: Session) -> None:
        """Integrate a live Database session for transaction routing.

        Args:
            session (Session): The active SQLAlchemy session context.
        """
        self.session = session

    def fetch_existing_user_by_email(self, email: str) -> Optional[User]:
        """Query the persistent data store for a unique user matching an email string.

        Args:
            email (str): The requested user's email credential.

        Returns:
            Optional[User]: A resolved user object representation, or None.
        """
        return self.session.query(User).filter_by(email=email).first()

    def authenticate_user(self, user: UserLogin):
        """Cross-reference submitted credentials against backend cryptographic hashes.

        Args:
            user (UserLogin): Extracted schema properties dictating email and raw password.

        Returns:
            User: The validated active user record.

        Raises:
            HTTPException: If the email does not resolve or if cryptographic verifications fail.
        """
        db_user = self.fetch_existing_user_by_email(email=user.email)
        if not db_user:
            log_then_raise_unauthorized_error(
                message=f"Unable to find user with {user.email} id"
            )

        if not verify_password(
            plain_password=user.password, hashed_password=db_user.password_hash
        ):
            log_then_raise_unauthorized_error(message="Invalid email or password")

        return db_user

    def create_user(self, user: UserCreate) -> User:
        """Register and construct a brand new system user.

        Computes the target password hashing string prior to pushing the commit.

        Args:
            user (UserCreate): Safe structural representation containing sign-up payload.

        Returns:
            User: The mapped, created, and auto-refreshed SQLAlchemy object.
        """
        new_user = User(
            name=user.name,
            email=user.email,
            password_hash=hash_password(password=user.password),
        )

        add_commit_refresh_db(object=new_user, db=self.session)

        return new_user
