from abc import ABC, abstractmethod


class AbstractDataService(ABC):
    """Abstract base class for data ingestion services."""

    @abstractmethod
    def add_pdf_as_embedding(
        self, content: bytes, filename: str, user_id: int, book_id: int | None = None
    ) -> tuple[str, int, int] | str:
        """Process Raw PDF bytes and store its vectorized representation."""

    @abstractmethod
    def delete_book_embeddings(self, book_id: int, user_id: int) -> None:
        """Delete vector chunks for a book."""
