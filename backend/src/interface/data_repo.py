from abc import ABC, abstractmethod


class AbstractDataRepo(ABC):
    """Abstract base class for vector data repository operations.

    Defines the contract for storing and indexing vectorized documents.
    """

    @abstractmethod
    def add_documents(self, documents: list) -> None:
        """Add new documents to the underlying vector database.

        Args:
            documents (list): A list of processed document objects ready for indexing.
        """

    @abstractmethod
    def check_existing_hash(self, hash: str) -> bool:
        """Query pgvector directly using raw cursors to verify a document's presence.

        Uses explicit raw PostgreSQL queries to scan `langchain_pg_embedding` metadata,
        deduplicating inputs based on pre-calculated file content hashing.

        Args:
            hash (str): The target SHA digest string embedded in metadata.

        Returns:
            bool: True if the uploaded file signature already exists within the system's vector database.
        """
