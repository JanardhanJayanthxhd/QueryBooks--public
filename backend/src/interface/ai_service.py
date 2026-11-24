from abc import ABC, abstractmethod


class AbstractAIService(ABC):
    """Abstract base class for AI services.

    Defines the standard interface for AI model-backed chat operations.
    """

    @abstractmethod
    def chat(
        self, query: str, user_id: int, book_id: int, history: list | None = None
    ) -> tuple:
        """Handle a chat interaction for a user scoped to a book.

        Args:
            query (str): The user's query text.
            user_id (int): The unique identifier of the user.
            book_id (int): The book to scope retrieval to.
            history (list | None): Prior chat messages for contextualization.

        Returns:
            tuple: A tuple containing the generated response text, token cost metadata,
                and source documents/metadata.
        """
