from abc import ABC, abstractmethod

from langchain_text_splitters import RecursiveCharacterTextSplitter


class AbstractDataRepo(ABC):
    """Abstract base class for vector data repository operations.

    Defines the contract for storing and indexing vectorized documents.
    """

    @property
    @abstractmethod
    def text_splitter(self) -> RecursiveCharacterTextSplitter:
        """Create the configured document chunker."""

    @abstractmethod
    def add_documents(self, documents: list) -> None:
        """Add new documents to the underlying vector database.

        Args:
            documents (list): A list of processed document objects ready for indexing.
        """

    @abstractmethod
    def check_existing_hash(self, hash: str, user_id: int) -> bool:
        """Check whether a document hash already exists for a user in the vector store."""

    @abstractmethod
    def delete_documents_by_book_id(
        self, book_id: int, user_id: int | None = None
    ) -> None:
        """Delete all vector chunks associated with a book for a user."""

    @abstractmethod
    def delete_documents_by_user_id(self, user_id: int) -> None:
        """Delete all vector chunks associated with a user."""

    @abstractmethod
    def count_book_embeddings(
        self, book_id: int, user_id: int | None = None
    ) -> int:
        """Count vector chunks associated with a book."""

    @abstractmethod
    def count_books_embeddings(
        self, book_ids: list[int], user_id: int | None = None
    ) -> dict[int, int]:
        """Count vector chunks associated with multiple books."""
