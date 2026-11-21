from src.exceptions.base import BaseAppException


class PDFUploadException(BaseAppException):
    """Exception raised when uploading or processing a PDF fails."""

    def __init__(
        self, message: str = "Error while uploading file. Please try again."
    ) -> None:
        super().__init__(
            message=message,
            status_code=500,
            error_code="PDF_UPLOAD_FAILED",
        )


class WebContentUploadException(BaseAppException):
    """Exception raised when uploading or processing web content fails."""

    def __init__(
        self, message: str = "Error while uploading web content. Please try again."
    ) -> None:
        super().__init__(
            message=message,
            status_code=500,
            error_code="WEB_CONTENT_UPLOAD_FAILED",
        )
