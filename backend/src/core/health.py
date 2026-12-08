from collections.abc import Callable

import httpx
import redis
from sqlalchemy.exc import SQLAlchemyError

from src.core.constants import redis_client, settings
from src.core.log import get_logger

logger = get_logger(__name__)


def check_redis() -> None:
    redis_client.ping()


def check_llm_provider() -> None:
    if settings.LLM_PROVIDER == "ollama":
        url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/tags"
        headers = None
    else:
        url = "https://api.openai.com/v1/models"
        headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}

    with httpx.Client(timeout=2.0) as client:
        response = client.get(url, headers=headers)
        response.raise_for_status()


def run_health_checks(database_check: Callable[[], object]) -> dict[str, str]:
    """Run connectivity checks for the database, Redis, and configured LLM."""
    checks = {
        "database": database_check,
        "redis": check_redis,
        settings.LLM_PROVIDER: check_llm_provider,
    }
    results: dict[str, str] = {}

    for name, check in checks.items():
        try:
            check()
        except (
            SQLAlchemyError,
            redis.RedisError,
            httpx.HTTPError,
            httpx.InvalidURL,
        ):
            logger.exception("Health check failed for %s", name)
            results[name] = "unavailable"
        else:
            results[name] = "ok"

    return results


def required_health_failures(results: dict[str, str]) -> list[str]:
    """Return failed required dependencies; Redis is optional for this service."""
    return [
        name
        for name in ("database", settings.LLM_PROVIDER)
        if results[name] == "unavailable"
    ]
