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


def test_init_schema_runs_alembic_and_procrastinate_on_fresh_db(monkeypatch):
    from unittest.mock import MagicMock

    from src.workers import init_schema as init_mod

    mock_conn = MagicMock()
    mock_conn.execute.return_value.one.return_value = (None, None, None)
    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = mock_conn

    mock_upgrade = MagicMock()
    mock_proc = MagicMock()

    monkeypatch.setattr(init_mod, "engine", mock_engine)
    monkeypatch.setattr(init_mod.command, "upgrade", mock_upgrade)
    monkeypatch.setattr(init_mod, "procrastinate_app", mock_proc)

    init_mod.init_schema()

    mock_upgrade.assert_called_once()
    mock_proc.open.assert_called_once()
    mock_proc.schema_manager.apply_schema.assert_called_once()


def test_init_schema_skips_procrastinate_when_already_present(monkeypatch):
    from unittest.mock import MagicMock

    from src.workers import init_schema as init_mod

    mock_conn = MagicMock()
    mock_conn.execute.return_value.one.return_value = (
        "alembic_version",
        "user",
        "procrastinate_jobs",
    )
    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = mock_conn

    mock_upgrade = MagicMock()
    mock_proc = MagicMock()

    monkeypatch.setattr(init_mod, "engine", mock_engine)
    monkeypatch.setattr(init_mod.command, "upgrade", mock_upgrade)
    monkeypatch.setattr(init_mod, "procrastinate_app", mock_proc)

    init_mod.init_schema()

    mock_upgrade.assert_called_once()
    mock_proc.schema_manager.apply_schema.assert_not_called()
