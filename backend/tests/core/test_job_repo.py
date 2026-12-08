from src.models.book import Book, BookUploadStatus
from src.models.job import JobStatus
from src.repository.job_repo import JobRepository


def test_create_ingestion_job(test_db_session, test_user):
    book = Book(
        user_id=test_user.id,
        title="Queued book",
        original_filename="queued.pdf",
        file_path=None,
        file_hash="queued-book-hash",
        page_count=0,
        chunk_count=0,
        status=BookUploadStatus.PROCESSING,
    )
    test_db_session.add(book)
    test_db_session.commit()
    test_db_session.refresh(book)

    job = JobRepository(session=test_db_session).create_ingestion_job(
        book_id=book.id, status=JobStatus.QUEUED
    )

    assert job.id is not None
    assert job.book_id == book.id
    assert job.status == JobStatus.QUEUED.value
    assert job.book.id == book.id
