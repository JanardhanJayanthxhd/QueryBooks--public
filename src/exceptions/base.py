class BaseAppException(Exception):
    """Base exception class for all application-level errors.

    Custom exceptions should inherit from this class to ensure consistent
    error handling and response formatting across the entire app.

    Attributes:
        message (str): A human-readable description of the error.
        status_code (int): Expected HTTP status code (e.g., 400, 404, 500).
        error_code (str): A constant key representing the specific error type.
    """

    def __init__(
        self, message: str, status_code: int = 400, error_code: str = "APP_ERROR"
    ) -> None:
        """Initialize the BaseAppException.

        Args:
            message (str): Explanatory error message.
            status_code (int, optional): The HTTP status code to return. Defaults to 400.
            error_code (str, optional): Programmatic error identifier. Defaults to "APP_ERROR".
        """
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message=message)
