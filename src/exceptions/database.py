from src.exceptions.base import BaseAppException


class ExistingUserException(BaseAppException):
    """Exception raised when a user registration encounters a conflict.

    This usually occurs when attempting to register an email or username
    that is already present in the database.
    """

    def __init__(self, message: str) -> None:
        """Initialize the ExistingUserException.

        Sets the status code to 409 (Conflict) to indicate duplicate entry.

        Args:
            message (str): Details about the duplicate user issue.
        """
        super().__init__(
            message=message, status_code=409, error_code="USER_ALREADY_EXISTS"
        )
