from src.exceptions.base import BaseAppException


class UnsupportedLLMProviderException(BaseAppException):
    """Exception raised when an unsupported LLM provider is configured."""

    def __init__(self, message: str = "Unsupported llm provider") -> None:
        super().__init__(
            message=message,
            status_code=500,
            error_code="UNSUPPORTED_LLM_PROVIDER",
        )
