import asyncio
import uuid

from langchain_core.documents import Document

from src.core.constants import EMBED_BATCH_SIZE
from src.core.log import get_logger
from src.repository.data_repo import DataRepository
from src.services.data_service import DataService
from src.workers.deletion_worker import cleanup_book
from src.workers.queue import procrastinate_app
from src.workers.utility import (
    claim_job_running_sync,
    is_cancellation_requested_sync,
    load_job_and_book_sync,
    mark_job_cancelled_sync,
    mark_job_failed_sync,
    mark_ready_and_completed_sync,
    update_ingestion_progress_sync,
)

logger = get_logger(__name__)


async def acknowledge_cancellation(job_id: uuid.UUID, book_id: int) -> None:
    await asyncio.to_thread(mark_job_cancelled_sync, job_id)
    logger.info(
        "Worker acknowledged cancellation for book_id=%s job_id=%s; enqueuing cleanup",
        book_id,
        job_id,
    )
    await cleanup_book.defer_async(book_id=str(book_id))


async def abort_if_cancelled(job_id: uuid.UUID, book_id: int) -> bool:
    if not await asyncio.to_thread(
        is_cancellation_requested_sync, job_id, book_id
    ):
        return False

    await acknowledge_cancellation(job_id, book_id)
    return True


@procrastinate_app.task(name="ingest_book")
async def ingest_book(job_id: str) -> None:
    job_uuid = uuid.UUID(job_id)
    loaded = await asyncio.to_thread(load_job_and_book_sync, job_uuid)
    if loaded is None:
        logger.warning("ingest_book skipped: job_id=%s not found", job_id)
        return

    book_id, user_id, file_path, file_hash, original_filename = loaded
    if await abort_if_cancelled(job_uuid, book_id):
        return

    claimed_count = await asyncio.to_thread(claim_job_running_sync, job_uuid)
    if claimed_count != 1:
        if await abort_if_cancelled(job_uuid, book_id):
            return
        logger.info(
            "ingest_book skipped: job_id=%s was not queued when claimed", job_id
        )
        return

    if await abort_if_cancelled(job_uuid, book_id):
        return

    try:
        data_service = DataService(repo=DataRepository())
        if file_path is None:
            raise FileNotFoundError(f"No durable PDF path is stored for book {book_id}")

        logger.info("Loading PDF for book_id=%s from %s", book_id, file_path)
        pages: list[Document] = await asyncio.to_thread(
            data_service.load_pdf_document, file_path
        )
        chunks = await asyncio.to_thread(data_service.split_documents, pages)

        for chunk_index, document in enumerate(chunks):
            document.metadata = {
                **document.metadata,
                "book_id": book_id,
                "user_id": user_id,
                "hash": file_hash,
                "source": original_filename,
                "title": original_filename,
                "chunk_index": chunk_index,
            }

        page_count = len(pages)
        chunk_count = len(chunks)
        await asyncio.to_thread(
            update_ingestion_progress_sync,
            book_id,
            job_uuid,
            page_count,
            0,
        )

        if await abort_if_cancelled(job_uuid, book_id):
            return

        for batch_start in range(0, chunk_count, EMBED_BATCH_SIZE):
            if await abort_if_cancelled(job_uuid, book_id):
                return

            batch = chunks[batch_start : batch_start + EMBED_BATCH_SIZE]
            await asyncio.to_thread(data_service.add_documents, batch)

            if await abort_if_cancelled(job_uuid, book_id):
                return

            await asyncio.to_thread(
                update_ingestion_progress_sync,
                book_id,
                job_uuid,
                page_count,
                batch_start + len(batch),
            )

        if await abort_if_cancelled(job_uuid, book_id):
            return

        completed = await asyncio.to_thread(
            mark_ready_and_completed_sync,
            book_id,
            job_uuid,
            page_count,
            chunk_count,
        )
        if not completed:
            await acknowledge_cancellation(job_uuid, book_id)
            return

        logger.info(
            "Ingestion completed for book_id=%s (%s chunks)", book_id, chunk_count
        )
    except Exception as exc:
        logger.exception("Ingestion failed for book_id=%s job_id=%s", book_id, job_uuid)
        await asyncio.to_thread(
            mark_job_failed_sync, job_uuid, book_id, str(exc)
        )
        if await asyncio.to_thread(
            is_cancellation_requested_sync, job_uuid, book_id
        ):
            await acknowledge_cancellation(job_uuid, book_id)
            return
        raise
