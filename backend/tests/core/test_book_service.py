from unittest.mock import MagicMock

from src.models.book import Book, BookUploadStatus
from src.models.job import IngestionJob, JobStatus
from src.repository.book_repo import BookRepository
from src.services.book_service import BookService


def create_book_and_job(test_db_session, test_user, job_status):
    book = Book(
        user_id=test_user.id,
        title="Book",
        original_filename="book.pdf",
        file_path="book.pdf",
        file_hash=f"book-hash-{job_status}",
        page_count=1,
        chunk_count=1,
        status=BookUploadStatus.PROCESSING,
    )
    test_db_session.add(book)
    test_db_session.commit()
    test_db_session.refresh(book)

    job = IngestionJob(book_id=book.id, status=job_status.value)
    test_db_session.add(job)
    test_db_session.commit()
    return book, job


def test_delete_processing_book_requests_job_cancellation(test_db_session, test_user):
    book, job = create_book_and_job(test_db_session, test_user, JobStatus.QUEUED)
    service = BookService(
        repo=BookRepository(test_db_session),
        data_service=MagicMock(),
        cache_service=MagicMock(),
    )

    cleanup_can_start = service.delete_book(book_id=book.id, user_id=test_user.id)

    test_db_session.refresh(book)
    test_db_session.refresh(job)
    assert cleanup_can_start is False
    assert book.status == BookUploadStatus.DELETING
    assert job.status == JobStatus.CANCEL_REQUESTED.value


def test_delete_completed_book_can_enqueue_cleanup(test_db_session, test_user):
    book, _ = create_book_and_job(test_db_session, test_user, JobStatus.COMPLETED)
    book.status = BookUploadStatus.READY
    test_db_session.commit()
    service = BookService(
        repo=BookRepository(test_db_session),
        data_service=MagicMock(),
        cache_service=MagicMock(),
    )

    cleanup_can_start = service.delete_book(book_id=book.id, user_id=test_user.id)

    assert cleanup_can_start is True
    assert book.status == BookUploadStatus.DELETING
