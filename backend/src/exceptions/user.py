from src.exceptions.base import BaseAppException


class UserRegistrationException(BaseAppException):
    """Exception raised when user registration fails unexpectedly."""

    def __init__(
        self, message: str = "Internal server error occured try again later"
    ) -> None:
        super().__init__(
            message=message,
            status_code=500,
            error_code="USER_REGISTRATION_FAILED",
        )


class UserLoginException(BaseAppException):
    """Exception raised when user login fails unexpectedly."""

    def __init__(
        self, message: str = "Internal server error occured try again later"
    ) -> None:
        super().__init__(
            message=message,
            status_code=500,
            error_code="USER_LOGIN_FAILED",
        )
