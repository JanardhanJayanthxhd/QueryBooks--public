from typing import Optional

from src.core.constants import settings
from src.core.log import get_logger
from src.core.utility import CacheDetails
from src.interface.cache_repo import AbstractCacheRepo
from src.interface.cache_service import AbstractCacheService

logger = get_logger(__name__)


class CacheService(AbstractCacheService):
    """Business logic service for managing the retrieval and persistence of LLM responses.

    Acts as an intermediary layer between the AI generation components and the
    database repositories to offload repetitive database operations.
    """

    def __init__(self, repo: AbstractCacheRepo) -> None:
        """Initialize the CacheService.

        Args:
            repo (AbstractCacheRepo): The abstract repository interface for caching operations.
        """
        self.repo = repo

    def save_to_cache(
        self,
        details: CacheDetails,
        response: str,
        idx: int = 0,
    ) -> None:
        """Save or logically update a cached LLM text generation sequence.

        Args:
            details (CacheDetails): Structural encapsulation of metadata including user ID.
            response (str): The returned text completion to commit to cache.
            idx (int, optional): Identifier for conversation turns. Defaults to 0.
        """
        existing_cache = self.repo.fetch_cache_by_prompt_and_response(
            details=details, response=response, llm=settings.LLM_NAME, idx=idx
        )
        if existing_cache:
            self.repo.update_cache(existing_cahce=existing_cache)
        else:
            self.repo.add_cache(
                details=details, llm=settings.LLM_NAME, idx=idx, response=response
            )

    def get_cached_response(
        self,
        details: CacheDetails,
    ) -> Optional[str]:
        """Fetch an exactly matching previously stored response string.

        Args:
            details (CacheDetails): Metadata object specifying the database query parameters.

        Returns:
            Optional[str]: The raw response text on a cache hit, or None on a failure.
        """
        cached = self.repo.fetch_cache_by_prompt(details=details, llm=settings.LLM_NAME)
        if cached:
            logger.info(f"Cache HIT for user: {details.user_id}")
            return cached.response

        logger.info(f"Cache HIT for user: {details.user_id}")
        return None
