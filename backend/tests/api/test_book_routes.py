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


def test_list_and_get_books_include_job_and_embeddings_count(
    client, auth_headers, test_db_session, test_user
):
    from src.api.main import app
    from src.api.routes import books as books_routes
    from src.models.job import IngestionJob, JobStatus

    book = Book(
        user_id=test_user.id,
        title="Ingesting Book",
        original_filename="ingesting.pdf",
        file_path="ingesting.pdf",
        file_hash="hash-123",
        page_count=10,
        chunk_count=64,
        status=BookUploadStatus.PROCESSING,
    )
    test_db_session.add(book)
    test_db_session.commit()
    test_db_session.refresh(book)

    job = IngestionJob(
        book_id=book.id,
        status=JobStatus.RUNNING.value,
        error=None,
    )
    test_db_session.add(job)
    test_db_session.commit()
    test_db_session.refresh(job)

    data_service = MagicMock()
    data_service.count_books_embeddings.return_value = {book.id: 32}
    data_service.count_book_embeddings.return_value = 32
    app.dependency_overrides[books_routes.get_data_service] = lambda: data_service

    list_resp = client.get("/books", headers=auth_headers)
    assert list_resp.status_code == status.HTTP_200_OK
    listed = list_resp.json()["message"]["books"]
    assert len(listed) == 1
    assert listed[0]["id"] == book.id
    assert listed[0]["chunk_count"] == 64
    assert listed[0]["embeddings_count"] == 32
    assert listed[0]["status"] == "processing"
    assert listed[0]["job"]["id"] == str(job.id)
    assert listed[0]["job"]["status"] == JobStatus.RUNNING.value

    get_resp = client.get(f"/books/{book.id}", headers=auth_headers)
    assert get_resp.status_code == status.HTTP_200_OK
    fetched = get_resp.json()["message"]["book"]
    assert fetched["embeddings_count"] == 32
    assert fetched["job"]["id"] == str(job.id)


def test_rename_book_returns_book_status_response(
    client, auth_headers, test_db_session, test_user
):
    from src.api.main import app
    from src.api.routes import books as books_routes

    book = Book(
        user_id=test_user.id,
        title="Old Title",
        original_filename="old.pdf",
        file_path="old.pdf",
        file_hash="hash-rename",
        page_count=5,
        chunk_count=12,
        status=BookUploadStatus.READY,
    )
    test_db_session.add(book)
    test_db_session.commit()
    test_db_session.refresh(book)

    data_service = MagicMock()
    data_service.count_book_embeddings.return_value = 12
    app.dependency_overrides[books_routes.get_data_service] = lambda: data_service

    resp = client.patch(
        f"/books/{book.id}",
        json={"title": "New Title"},
        headers=auth_headers,
    )
    assert resp.status_code == status.HTTP_200_OK
    body = resp.json()["message"]["book"]
    assert body["title"] == "New Title"
    assert body["embeddings_count"] == 12
    assert body["job"] is None


def test_upload_book_falls_back_to_sync_defer_when_async_app_not_open(
    client, auth_headers, mock_pdf_file, test_user, monkeypatch
):
    from procrastinate.exceptions import AppNotOpen

    from src.api.main import app
    from src.api.routes import books as books_routes

    book_service = MagicMock()
    book_service.create_processing_book.return_value = Book(
        id=22,
        user_id=test_user.id,
        title="sync-fallback",
        original_filename="sync-fallback.pdf",
        file_path="sync-fallback.pdf",
        file_hash="sync-hash",
        page_count=0,
        chunk_count=0,
        status=BookUploadStatus.PROCESSING,
    )
    job = MagicMock(id=uuid.uuid4())
    job_service = MagicMock()
    job_service.create_new_job.return_value = job
    data_service = MagicMock()

    defer_async = AsyncMock(side_effect=AppNotOpen)
    defer_sync = MagicMock()
    monkeypatch.setattr(books_routes.ingest_book, "defer_async", defer_async)
    monkeypatch.setattr(books_routes.ingest_book, "defer", defer_sync)

    app.dependency_overrides[books_routes.get_book_service] = lambda: book_service
    app.dependency_overrides[books_routes.get_data_service] = lambda: data_service
    app.dependency_overrides[books_routes.get_job_service] = lambda: job_service

    response = client.post(
        "/books",
        files={
            "file": ("sync-fallback.pdf", BytesIO(mock_pdf_file), "application/pdf")
        },
        headers=auth_headers,
    )

    assert response.status_code == status.HTTP_202_ACCEPTED
    defer_async.assert_awaited_once_with(job_id=str(job.id))
    defer_sync.assert_called_once_with(job_id=str(job.id))
