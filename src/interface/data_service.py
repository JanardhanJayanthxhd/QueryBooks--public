from abc import ABC, abstractmethod


class AbstractDataService(ABC):
    """Abstract base class for data ingestion services.

    Handles high-level extraction and processing of different data sources into embeddings.
    """

    @abstractmethod
    def add_web_content_as_embedding(self, url: str, user_id: int) -> str:
        """Scrape web content and store its vectorized representation.

        Args:
            url (str): The target web URL to scrape.
            user_id (int): The ID of the user requesting the ingestion.

        Returns:
            str: Status or identifier of the ingested document.
        """
        pass

    @abstractmethod
    def add_pdf_as_embedding(self, content: bytes, filename: str, user_id: int) -> str:
        """Process Raw PDF bytes and store its vectorized representation.

        Args:
            content (bytes): The raw byte content of the PDF file.
            filename (str): The name of the uploaded PDF.
            user_id (int): The ID of the user uploading the file.

        Returns:
            str: Status or identifier of the ingested document.
        """
        pass
