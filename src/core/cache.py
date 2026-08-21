from typing import Optional

from sqlalchemy.orm import Session
from src.core.constants import AIModels
from src.core.log import get_logger
from src.core.utility import CacheDetails
from src.models.cache import UserLLMCache

logger = get_logger(__name__)


def save_to_cache(
    session: Session,
    details: CacheDetails,
    response: str,
    llm: str = AIModels.GPT_4o_MINI.value,
    idx: int = 0,
):
    """Save a generated LLM response to the database cache.

    Args:
        session (Session): The active SQLAlchemy database session.
        details (CacheDetails): The structured cache detailing user and prompt context.
        response (str): The newly generated response to cache.
        llm (str, optional): The name of the LLM provider/model used. Defaults to AIModels.GPT_4o_MINI.value.
        idx (int, optional): The order index of the message. Defaults to 0.
    """
    existing = (
        session.db.query(UserLLMCache)
        .filter_by(
            user_id=details.user_id,
            prompt=details.question,
            llm=llm,
            idx=idx,
            response=response,
        )
        .first()
    )

    if existing:
        existing.response = response
        logger.info(f"Updated cache for user id: {details.user_id}")
    else:
        new_cache = UserLLMCache(
            user_id=details.user_id,
            prompt=details.question,
            llm=llm,
            idx=idx,
            response=response,
        )
        session.db.add(new_cache)
        logger.info(f"Cached new response for user id: {details.user_id}")

    session.db.commit()


def get_cached_response(
    session: Session, details: CacheDetails, llm: str = AIModels.GPT_4o_MINI.value
) -> Optional[str]:
    """Retrieve a previously cached response for a given prompt and user.

    Args:
        session (Session): The active SQLAlchemy database session.
        details (CacheDetails): The caching parameters containing the user's prompt.
        llm (str, optional): The LLM identifier. Defaults to AIModels.GPT_4o_MINI.value.

    Returns:
        Optional[str]: The parsed cached response string if found, otherwise None.
    """
    cached = (
        session.db.query(UserLLMCache)
        .filter_by(user_id=details.user_id, prompt=details.question, llm=llm)
        .first()
    )

    if cached:
        logger.info(f"Cache HIT for user: {details.user_id}")
        return cached.response

    logger.info(f"Cache HIT for user: {details.user_id}")
    return None
