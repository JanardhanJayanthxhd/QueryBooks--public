from abc import ABC, abstractmethod


class AbstractAIService(ABC):
    """Abstract base class for AI services.

    Defines the standard interface for AI model-backed chat operations.
    """

    @abstractmethod
    def chat(self, query: str, user_id: int) -> tuple:
        """Handle a chat interaction for a user.

        Args:
            query (str): The user's query text.
            user_id (int): The unique identifier of the user.

        Returns:
            tuple: A tuple containing the generated response text and token cost metadata.
        """
