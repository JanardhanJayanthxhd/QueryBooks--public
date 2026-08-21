from typing import Optional

from sqlalchemy.orm import Session
from src.core.log import get_logger
from src.core.utility import CacheDetails
from src.interface.cache_repo import AbstractCacheRepo
from src.models.cache import UserLLMCache

logger = get_logger(__name__)


class CacheRepository(AbstractCacheRepo):
    """Concrete repository implementation for LLM caching.

    Provides database access methods to manage the retrieval, creation, and
    updating of generated LLM responses using SQLAlchemy sessions.
    """

    def __init__(self, session: Session) -> None:
        """Initialize the repository with an active database session.

        Args:
            session (Session): The core database transaction manager.
        """
        self.session = session

    def fetch_cache_by_prompt_and_response(
        self, details: CacheDetails, response: str, llm: str, idx: int = 0
    ) -> Optional[UserLLMCache]:
        """Fetch a specific cached event matching exactly to a context and a previous response.

        Args:
            details (CacheDetails): Information linking the user and their prompt.
            response (str): The exact historically generated response text.
            llm (str): Identifier of the LLM provider mapping to this cache.
            idx (int, optional): The prompt sequence index. Defaults to 0.

        Returns:
            Optional[UserLLMCache]: The matched ORM model instance, or None if not found.
        """
        return (
            self.session.query(UserLLMCache)
            .filter_by(
                user_id=details.user_id,
                prompt=details.question,
                llm=llm,
                idx=idx,
                response=response,
            )
            .first()
        )

    def fetch_cache_by_prompt(self, details: CacheDetails, llm: str):
        """Retrieve the primary cached response mapped to an initial prompt.

        Args:
            details (CacheDetails): The encapsulation of the user id and query.
            llm (str): The specific language model identifier.

        Returns:
            UserLLMCache: The matched cached entity.
        """
        return (
            self.session.query(UserLLMCache)
            .filter_by(user_id=details.user_id, prompt=details.question, llm=llm)
            .first()
        )

    def update_cache(self, existing_cache: UserLLMCache, new_response: str) -> None:
        """Update an existing cached entity with a completely new text response.

        Args:
            existing_cache (UserLLMCache): The fetched database instance to modify.
            new_response (str): The newly generated response to store.
        """
        existing_cache.response = new_response
        self.session.commit()
        logger.info("Updated cache")

    def add_cache(
        self, details: CacheDetails, llm: str, idx: int, response: str
    ) -> None:
        """Insert and save a brand new LLM response into the caching table.

        Args:
            details (CacheDetails): Encapsulation of the user ID and query.
            llm (str): The associated LLM provider string.
            idx (int): A sequence identifier for ordered requests.
            response (str): The resulting generated payload.
        """
        pass
        new_cache = UserLLMCache(
            user_id=details.user_id,
            prompt=details.question,
            llm=llm,
            idx=idx,
            response=response,
        )
        self.session.add(new_cache)
        self.session.commit()
        logger.info(f"Cached new response for user id: {details.user_id}")
