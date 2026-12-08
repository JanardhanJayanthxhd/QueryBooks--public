import asyncio
import uuid
from pathlib import Path
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from procrastinate.exceptions import AppNotOpen
from sqlalchemy.orm import Session

from src.core.constants import ResponseType, settings
from src.core.database import get_db
from src.core.log import get_logger
from src.core.session_utility import authenticate_user
from src.core.utility import hash_bytes
from src.interface.book_service import AbstractBookService
from src.interface.data_service import AbstractDataService
from src.interface.job_service import AbstractJobService
from src.models.book import Book
from src.models.job import IngestionJob, JobStatus
from src.models.user import User
from src.repository.book_repo import BookRepository
from src.repository.data_repo import DataRepository
from src.repository.job_repo import JobRepository
from src.schema.book import BookRenameRequest, BookStatusResponse, IngestionJobOut
from src.schema.response import APIResponse
from src.services.book_service import BookService
from src.services.data_service import DataService
from src.services.job_service import JobService
from src.workers.deletion_worker import cleanup_book
from src.workers.ingestion_worker import ingest_book

books = APIRouter()
logger = get_logger(__name__)


def get_book_service(db: Session = Depends(get_db)) -> AbstractBookService:
    return BookService(
        repo=BookRepository(session=db), data_service=DataService(repo=DataRepository())
    )


def get_data_service() -> AbstractDataService:
    return DataService(repo=DataRepository())


def get_job_service(db: Session = Depends(get_db)) -> AbstractJobService:
    return JobService(job_repo=JobRepository(session=db))


async def defer_task(task: Any, **kwargs: Any) -> Any:
    """Enqueue a Procrastinate task, falling back to sync defer if only the sync pool is open."""
    try:
        return await task.defer_async(**kwargs)
    except AppNotOpen:
        return await asyncio.to_thread(task.defer, **kwargs)


def _build_book_status(
    session: Session, book: Book, embeddings_count: int
) -> BookStatusResponse:
    """Assemble live status for a book: its metadata, latest job, and embedding count."""
    latest_job = (
        session.query(IngestionJob)
        .filter(IngestionJob.book_id == book.id)
        .order_by(IngestionJob.updated_at.desc())
        .first()
    )
    status_value = (
        book.status.value if hasattr(book.status, "value") else str(book.status)
    )
    return BookStatusResponse(
        id=book.id,
        user_id=book.user_id,
        title=book.title,
        original_filename=book.original_filename,
        file_hash=book.file_hash,
        page_count=book.page_count,
        chunk_count=book.chunk_count,
        status=status_value,
        created_at=book.created_at,
        embeddings_count=embeddings_count,
        job=(
            IngestionJobOut(
                id=latest_job.id,
                book_id=latest_job.book_id,
                status=latest_job.status,
                error=latest_job.error,
                updated_at=latest_job.updated_at,
            )
            if latest_job is not None
            else None
        ),
    )


@books.post("/books", response_model=APIResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_book(
    file: UploadFile = File(...),
    current_user: User = Depends(authenticate_user),
    book_service: AbstractBookService = Depends(get_book_service),
    data_service: AbstractDataService = Depends(get_data_service),
    job_service: AbstractJobService = Depends(get_job_service),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only supports .pdf files",
        )

    original_filename = Path(file.filename).name
    title = Path(original_filename).stem
    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )
    file_hash = hash_bytes(data=content)
    destination_path = (settings.STORAGE_DIR / f"{uuid.uuid4()}.pdf").resolve()
    book: Book | None = None
    try:
        await asyncio.to_thread(
            data_service.write_file_bytes, destination_path, content
        )
        book = await asyncio.to_thread(
            book_service.create_processing_book,
            user_id=current_user.id,
            title=title,
            original_filename=original_filename,
            file_hash=file_hash,
            file_path=str(destination_path),
        )
        job = await asyncio.to_thread(
            job_service.create_new_job,
            book_id=book.id,
            status=JobStatus.QUEUED,
        )
        await defer_task(ingest_book, job_id=str(job.id))
    except HTTPException:
        if book is None:
            await asyncio.to_thread(destination_path.unlink, missing_ok=True)
        raise
    except Exception as e:
        logger.exception("Failed to create book: %s", e)
        if book is None:
            await asyncio.to_thread(destination_path.unlink, missing_ok=True)
        else:
            try:
                book_service.delete_book(book_id=book.id, user_id=current_user.id)
                await defer_task(cleanup_book, book_id=str(book.id))
            except Exception:
                logger.exception(
                    "Failed to clean up incomplete upload for book_id=%s", book.id
                )
        raise HTTPException(status_code=500, detail="Failed to create book") from e

    return APIResponse(
        response=ResponseType.SUCCESS,
        message={
            "book_id": book.id,
            "job_id": str(job.id),
            "status": book.status.value,
        },
    )


@books.get("/books", response_model=APIResponse)
def list_books(
    current_user: User = Depends(authenticate_user),
    db: Session = Depends(get_db),
    book_service: AbstractBookService = Depends(get_book_service),
    data_service: AbstractDataService = Depends(get_data_service),
):
    books_list = book_service.list_books(user_id=current_user.id)
    embedding_counts = data_service.count_books_embeddings(
        book_ids=[b.id for b in books_list], user_id=current_user.id
    )
    return APIResponse(
        response=ResponseType.SUCCESS,
        message={
            "books": [
                _build_book_status(
                    session=db,
                    book=b,
                    embeddings_count=embedding_counts.get(b.id, 0),
                ).model_dump(mode="json")
                for b in books_list
            ]
        },
    )


@books.get("/books/{book_id}", response_model=APIResponse)
def get_book(
    book_id: int,
    current_user: User = Depends(authenticate_user),
    db: Session = Depends(get_db),
    book_service: AbstractBookService = Depends(get_book_service),
    data_service: AbstractDataService = Depends(get_data_service),
):
    book = book_service.get_book(book_id=book_id, user_id=current_user.id)
    embeddings_count = data_service.count_book_embeddings(
        book_id=book.id, user_id=current_user.id
    )
    return APIResponse(
        response=ResponseType.SUCCESS,
        message={
            "book": _build_book_status(
                session=db, book=book, embeddings_count=embeddings_count
            ).model_dump(mode="json")
        },
    )


@books.patch("/books/{book_id}", response_model=APIResponse)
def rename_book(
    book_id: int,
    payload: BookRenameRequest,
    current_user: User = Depends(authenticate_user),
    db: Session = Depends(get_db),
    book_service: AbstractBookService = Depends(get_book_service),
    data_service: AbstractDataService = Depends(get_data_service),
):
    book = book_service.rename_book(
        book_id=book_id, user_id=current_user.id, title=payload.title
    )
    embeddings_count = data_service.count_book_embeddings(
        book_id=book.id, user_id=current_user.id
    )
    return APIResponse(
        response=ResponseType.SUCCESS,
        message={
            "book": _build_book_status(
                session=db, book=book, embeddings_count=embeddings_count
            ).model_dump(mode="json")
        },
    )


@books.delete("/books/{book_id}", response_model=APIResponse)
async def delete_book(
    book_id: int,
    current_user: User = Depends(authenticate_user),
    book_service: AbstractBookService = Depends(get_book_service),
):
    cleanup_can_start = book_service.delete_book(
        book_id=book_id, user_id=current_user.id
    )
    if cleanup_can_start:
        await defer_task(cleanup_book, book_id=str(book_id))
    return APIResponse(
        response=ResponseType.SUCCESS,
        message={"deleted": True, "book_id": book_id},
    )
