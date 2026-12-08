from abc import ABC, abstractmethod
from pathlib import Path

from langchain_core.documents import Document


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

    @abstractmethod
    def delete_user_embeddings(self, user_id: int) -> None:
        """Delete all vector chunks associated with a user."""

    @abstractmethod
    def write_file_bytes(self, destination_path: Path, file_bytes: bytes) -> None:
        """Persist uploaded bytes at the given path."""

    @abstractmethod
    def load_pdf_document(self, file_path: str) -> list[Document]:
        """Load non-empty pages from a persisted PDF."""

    @abstractmethod
    def split_documents(self, documents: list[Document]) -> list[Document]:
        """Split PDF pages into embedding-sized chunks."""

    @abstractmethod
    def add_documents(self, documents: list[Document]) -> None:
        """Persist document chunks and generate their embeddings."""

    @abstractmethod
    def count_book_embeddings(
        self, book_id: int, user_id: int | None = None
    ) -> int:
        """Count vector chunks stored for a book."""

    @abstractmethod
    def count_books_embeddings(
        self, book_ids: list[int], user_id: int | None = None
    ) -> dict[int, int]:
        """Count vector chunks stored for multiple books."""
