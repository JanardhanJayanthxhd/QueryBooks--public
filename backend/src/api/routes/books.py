import asyncio
import uuid
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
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
from src.models.job import JobStatus
from src.models.user import User
from src.repository.book_repo import BookRepository
from src.repository.data_repo import DataRepository
from src.repository.job_repo import JobRepository
from src.schema.book import BookRenameRequest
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


def book_to_dict(book: Book) -> dict:
    return {
        "id": book.id,
        "title": book.title,
        "original_filename": book.original_filename,
        "file_hash": book.file_hash,
        "page_count": book.page_count,
        "chunk_count": book.chunk_count,
        "status": book.status.value
        if hasattr(book.status, "value")
        else str(book.status),
        "created_at": book.created_at.isoformat() if book.created_at else None,
    }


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
        await ingest_book.defer_async(job_id=str(job.id))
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
                await cleanup_book.defer_async(book_id=str(book.id))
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
    book_service: AbstractBookService = Depends(get_book_service),
):
    books_list = book_service.list_books(user_id=current_user.id)
    return APIResponse(
        response=ResponseType.SUCCESS,
        message={"books": [book_to_dict(b) for b in books_list]},
    )


@books.get("/books/{book_id}", response_model=APIResponse)
def get_book(
    book_id: int,
    current_user: User = Depends(authenticate_user),
    book_service: AbstractBookService = Depends(get_book_service),
):
    book = book_service.get_book(book_id=book_id, user_id=current_user.id)
    return APIResponse(
        response=ResponseType.SUCCESS, message={"book": book_to_dict(book)}
    )


@books.patch("/books/{book_id}", response_model=APIResponse)
def rename_book(
    book_id: int,
    payload: BookRenameRequest,
    current_user: User = Depends(authenticate_user),
    book_service: AbstractBookService = Depends(get_book_service),
):
    book = book_service.rename_book(
        book_id=book_id, user_id=current_user.id, title=payload.title
    )
    return APIResponse(
        response=ResponseType.SUCCESS, message={"book": book_to_dict(book)}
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
        await cleanup_book.defer_async(book_id=str(book_id))
    return APIResponse(
        response=ResponseType.SUCCESS,
        message={"deleted": True, "book_id": book_id},
    )
