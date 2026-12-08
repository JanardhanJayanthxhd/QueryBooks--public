import uuid
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock

from fastapi import HTTPException, status

from src.models.book import Book, BookUploadStatus


def test_upload_duplicate_book_returns_conflict(
    client, auth_headers, mock_pdf_file
):
    from src.api.main import app
    from src.api.routes.books import get_book_service

    mock_service = MagicMock()
    mock_service.create_processing_book.side_effect = HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="This book is already in your library.",
    )
    app.dependency_overrides[get_book_service] = lambda: mock_service

    files = {"file": ("duplicate.pdf", BytesIO(mock_pdf_file), "application/pdf")}
    response = client.post("/books", files=files, headers=auth_headers)

    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json() == {"detail": "This book is already in your library."}
    mock_service.create_processing_book.assert_called_once()


def test_upload_book_enqueues_ingestion_job(
    client, auth_headers, mock_pdf_file, test_user, monkeypatch
):
    from src.api.main import app
    from src.api.routes import books as books_routes

    book_service = MagicMock()
    book_service.create_processing_book.return_value = Book(
        id=11,
        user_id=test_user.id,
        title="queued",
        original_filename="queued.pdf",
        file_path="queued.pdf",
        file_hash="test-hash",
        page_count=0,
        chunk_count=0,
        status=BookUploadStatus.PROCESSING,
    )
    job = MagicMock(id=uuid.uuid4())
    job_service = MagicMock()
    job_service.create_new_job.return_value = job
    data_service = MagicMock()
    defer_async = AsyncMock()
    monkeypatch.setattr(books_routes.ingest_book, "defer_async", defer_async)

    app.dependency_overrides[books_routes.get_book_service] = lambda: book_service
    app.dependency_overrides[books_routes.get_data_service] = lambda: data_service
    app.dependency_overrides[books_routes.get_job_service] = lambda: job_service

    response = client.post(
        "/books",
        files={"file": ("queued.pdf", BytesIO(mock_pdf_file), "application/pdf")},
        headers=auth_headers,
    )

    assert response.status_code == status.HTTP_202_ACCEPTED
    assert response.json()["message"] == {
        "book_id": 11,
        "job_id": str(job.id),
        "status": "processing",
    }
    job_service.create_new_job.assert_called_once_with(
        book_id=11, status=books_routes.JobStatus.QUEUED
    )
    defer_async.assert_awaited_once_with(job_id=str(job.id))
    data_service.write_file_bytes.assert_called_once()
