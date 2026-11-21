from src.exceptions.base import BaseAppException


class AIQueryException(BaseAppException):
    """Exception raised when a direct AI query fails."""

    def __init__(
        self, message: str = "Error while processing AI query. Please try again."
    ) -> None:
        super().__init__(
            message=message,
            status_code=500,
            error_code="AI_QUERY_FAILED",
        )
