import asyncio
import sys
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from sqlalchemy import text

from src.core.database import engine
from src.core.health import required_health_failures, run_health_checks
from src.core.log import get_logger
from src.models.base import Base
from src.workers.queue import procrastinate_app

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[Any, Any]:
    """Manage the application lifecycle for FastAPI.

    Checks database, Redis, and configured LLM-provider connectivity before
    creating the required database tables. Redis is optional; database and
    LLM-provider checks must pass for startup to continue.

    Args:
        app (FastAPI): The ASGI application instance.

    Yields:
        None: Control is yielded back to the FastAPI execution context.
    """
    logger.info("Starting application :)")
    with engine.connect() as connection:
        results = run_health_checks(lambda: connection.execute(text("SELECT 1")))
    failures = required_health_failures(results)
    if failures:
        raise RuntimeError(
            f"Startup health check failed for required dependencies: {', '.join(failures)}"
        )
    if results["redis"] == "unavailable":
        logger.warning("Startup health check degraded: Redis is unavailable")
    logger.info("Startup health checks passed: %s", results)
    Base.metadata.create_all(bind=engine)

    if sys.platform == "win32" and isinstance(
        asyncio.get_running_loop(), asyncio.ProactorEventLoop
    ):
        logger.warning(
            "Windows ProactorEventLoop detected; opening Procrastinate in sync pool mode"
        )
        with procrastinate_app.open():
            yield
    else:
        async with procrastinate_app.open_async():
            yield

    logger.info("Shutting down application :(")
