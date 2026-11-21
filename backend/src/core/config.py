from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

from src.core.database import engine
from src.core.log import get_logger
from src.models.base import Base

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[Any, Any]:
    """Manage the application lifecycle for FastAPI.

    Initializes essential connections on startup, specifically verifying
    and creating the required database tables based on defined SQLAlchemy models.

    Args:
        app (FastAPI): The ASGI application instance.

    Yields:
        None: Control is yielded back to the FastAPI execution context.
    """
    logger.info("Starting application :)")
    Base.metadata.create_all(bind=engine)

    yield

    logger.info("Shutting down application :(")
