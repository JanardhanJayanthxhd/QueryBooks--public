import asyncio
from pathlib import Path

from src.core.log import get_logger
from src.repository.data_repo import DataRepository
from src.services.cache_service import RedisChatCacheService
from src.services.data_service import DataService
from src.workers.queue import procrastinate_app
from src.workers.utility import (
    delete_book_record_sync,
    load_book_for_cleanup_sync,
)

logger = get_logger(__name__)


@procrastinate_app.task(name="cleanup_book", retry=3)
async def cleanup_book(book_id: str) -> None:
    book_id_int = int(book_id)
    book = await asyncio.to_thread(load_book_for_cleanup_sync, book_id_int)
    data_service = DataService(repo=DataRepository())
    cache_service = RedisChatCacheService()

    user_id: int | None = None
    file_path: str | None = None
    if book is not None:
        user_id, file_path = book

    await asyncio.to_thread(
        data_service.delete_book_embeddings, book_id_int, user_id
    )
    if user_id is not None:
        cache_service.delete_book_cache(user_id=user_id, book_id=book_id_int)

    if file_path is not None:
        await asyncio.to_thread(Path(file_path).unlink, missing_ok=True)

    await asyncio.to_thread(delete_book_record_sync, book_id_int)
    logger.info("Cleanup complete for book_id=%s", book_id_int)
