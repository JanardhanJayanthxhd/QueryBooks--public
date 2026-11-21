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
        pass
