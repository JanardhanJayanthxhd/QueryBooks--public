from src.exceptions.base import BaseAppException


class ChatQueryException(BaseAppException):
    """Exception raised when a chat/RAG query fails."""

    def __init__(
        self, message: str = "Error while chatting with AI, please try again."
    ) -> None:
        super().__init__(
            message=message,
            status_code=500,
            error_code="CHAT_QUERY_FAILED",
        )
