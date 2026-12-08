import uuid

from sqlalchemy import func

from src.core.database import session_local
from src.models.book import Book, BookUploadStatus
from src.models.job import IngestionJob, JobStatus


def load_job_and_book_sync(
    job_id: uuid.UUID,
) -> tuple[int, int, str | None, str, str] | None:
    with session_local() as session:
        row = (
            session.query(IngestionJob, Book)
            .join(Book, IngestionJob.book_id == Book.id)
            .filter(IngestionJob.id == job_id)
            .first()
        )
        if row is None:
            return None
        _, book = row
        return (
            book.id,
            book.user_id,
            book.file_path,
            book.file_hash,
            book.original_filename,
        )


def is_cancellation_requested_sync(job_id: uuid.UUID, book_id: int) -> bool:
    with session_local() as session:
        row = (
            session.query(IngestionJob.status, Book.status)
            .join(Book, IngestionJob.book_id == Book.id)
            .filter(IngestionJob.id == job_id, Book.id == book_id)
            .first()
        )
        if row is None:
            return True

        job_status, book_status = row
        return (
            job_status in (JobStatus.CANCEL_REQUESTED.value, JobStatus.CANCELLED.value)
            or book_status == BookUploadStatus.DELETING
        )


def mark_job_cancelled_sync(job_id: uuid.UUID) -> None:
    with session_local() as session:
        session.query(IngestionJob).filter(
            IngestionJob.id == job_id,
            IngestionJob.status.in_(
                (JobStatus.CANCEL_REQUESTED.value, JobStatus.CANCELLED.value)
            ),
        ).update(
            {
                IngestionJob.status: JobStatus.CANCELLED.value,
                IngestionJob.updated_at: func.now(),
            },
            synchronize_session=False,
        )
        session.commit()


def claim_job_running_sync(job_id: uuid.UUID) -> int:
    with session_local() as session:
        updated_count = (
            session.query(IngestionJob)
            .filter(
                IngestionJob.id == job_id,
                IngestionJob.status == JobStatus.QUEUED.value,
            )
            .update(
                {
                    IngestionJob.status: JobStatus.RUNNING.value,
                    IngestionJob.updated_at: func.now(),
                },
                synchronize_session=False,
            )
        )
        session.commit()
        return updated_count


def update_ingestion_progress_sync(
    book_id: int, job_id: uuid.UUID, page_count: int, chunk_count: int
) -> None:
    with session_local() as session:
        session.query(Book).filter(
            Book.id == book_id,
            Book.status == BookUploadStatus.PROCESSING,
        ).update(
            {Book.page_count: page_count, Book.chunk_count: chunk_count},
            synchronize_session=False,
        )
        session.query(IngestionJob).filter(IngestionJob.id == job_id).update(
            {IngestionJob.updated_at: func.now()}, synchronize_session=False
        )
        session.commit()


def mark_ready_and_completed_sync(
    book_id: int, job_id: uuid.UUID, page_count: int, chunk_count: int
) -> bool:
    with session_local() as session:
        updated_books = (
            session.query(Book)
            .filter(
                Book.id == book_id,
                Book.status == BookUploadStatus.PROCESSING,
            )
            .update(
                {
                    Book.status: BookUploadStatus.READY,
                    Book.page_count: page_count,
                    Book.chunk_count: chunk_count,
                },
                synchronize_session=False,
            )
        )
        if not updated_books:
            session.rollback()
            return False

        updated_jobs = session.query(IngestionJob).filter(
            IngestionJob.id == job_id,
            IngestionJob.status == JobStatus.RUNNING.value,
        ).update(
            {
                IngestionJob.status: JobStatus.COMPLETED.value,
                IngestionJob.updated_at: func.now(),
            },
            synchronize_session=False,
        )
        if not updated_jobs:
            session.rollback()
            return False
        session.commit()
        return True


def mark_job_failed_sync(job_id: uuid.UUID, book_id: int, error: str) -> None:
    with session_local() as session:
        session.query(IngestionJob).filter(
            IngestionJob.id == job_id,
            IngestionJob.status.notin_(
                (JobStatus.CANCEL_REQUESTED.value, JobStatus.CANCELLED.value)
            ),
        ).update(
            {
                IngestionJob.status: JobStatus.FAILED.value,
                IngestionJob.error: error,
                IngestionJob.updated_at: func.now(),
            },
            synchronize_session=False,
        )
        session.query(Book).filter(
            Book.id == book_id,
            Book.status == BookUploadStatus.PROCESSING,
        ).update(
            {Book.status: BookUploadStatus.FAILED},
            synchronize_session=False,
        )
        session.commit()


def load_book_for_cleanup_sync(book_id: int) -> tuple[int, str | None] | None:
    with session_local() as session:
        book = session.query(Book).filter(Book.id == book_id).first()
        if book is None:
            return None
        return book.user_id, book.file_path


def delete_book_record_sync(book_id: int) -> None:
    with session_local() as session:
        session.query(Book).filter(Book.id == book_id).delete(
            synchronize_session=False
        )
        session.commit()
