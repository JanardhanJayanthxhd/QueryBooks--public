from abc import ABC, abstractmethod

from src.core.utility import CacheDetails
from src.models.cache import UserLLMCache


class AbstractCacheRepo(ABC):
    """Abstract base class for cache repository operations.

    Defines the required database/storage operations for managing LLM response caches.
    """

    @abstractmethod
    def fetch_cache_by_prompt_and_response(
        self, details: CacheDetails, response: str, llm: str, idx: int
    ):
        """Fetch a specific cache entry matching the given prompt and response.

        Args:
            details (CacheDetails): Structured details including the prompt and user specifics.
            response (str): The previously cached response.
            llm (str): The LLM identifier used.
            idx (int): The specific index of the interaction.

        Returns:
            UserLLMCache: The matched cache record if found, else None.
        """
        pass

    @abstractmethod
    def fetch_cache_by_prompt(self, details: CacheDetails, llm: str):
        """Fetch a cache entry using only the prompt and LLM identifier.

        Args:
            details (CacheDetails): Details containing the prompt.
            llm (str): The standard LLM name/identifier.

        Returns:
            UserLLMCache: The matched cache record if found, else None.
        """
        pass

    @abstractmethod
    def update_cache(self, existing_cache: UserLLMCache, new_response: str) -> None:
        """Update an existing cache record with a new response.

        Args:
            existing_cache (UserLLMCache): The fetched cache entity to update.
            new_response (str): The updated response string to store.
        """
        pass

    @abstractmethod
    def add_cache(
        self, details: CacheDetails, llm: str, idx: int, response: str
    ) -> None:
        """Add a new response cache entry to the repository.

        Args:
            details (CacheDetails): Structured details of the query.
            llm (str): The LLM model name.
            idx (int): The index counter for the given user/prompt.
            response (str): The generated response text to cache.
        """
        pass
