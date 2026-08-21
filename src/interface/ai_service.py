from abc import ABC, abstractmethod


class AbstractAIService(ABC):
    """Abstract base class for AI services.

    Defines the standard interface for interacting with various AI models.
    """

    @abstractmethod
    def interact(self, user_message: str) -> tuple:
        """Process a user message and return a response.

        Args:
            user_message (str): The input message from the user.

        Returns:
            tuple: A tuple containing the generated response text and context/usage metadata.
        """
        pass

    @abstractmethod
    def chat(self, query: str, user_id: int) -> tuple:
        """Handle a continuous chat interaction for a user.

        Args:
            query (str): The user's query text.
            user_id (int): The unique identifier of the user.
        """
        pass
