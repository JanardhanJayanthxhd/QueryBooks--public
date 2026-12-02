from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from src.core.constants import ResponseType
from src.core.database import get_db
from src.core.jwt_utility import authenticate_user_from_token
from src.core.log import get_logger
from src.core.utility import hash_bytes
from src.interface.book_service import AbstractBookService
from src.models.book import Book
from src.models.user import User
from src.repository.book_repo import BookRepository
from src.repository.data_repo import DataRepository
from src.schema.book import BookRenameRequest
from src.schema.response import APIResponse
from src.services.book_service import BookService, process_book_ingestion
from src.services.data_service import DataService

books = APIRouter()
logger = get_logger(__name__)


def get_book_service(db: Session = Depends(get_db)) -> AbstractBookService:
    return BookService(
        repo=BookRepository(session=db), data_service=DataService(repo=DataRepository())
    )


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
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(authenticate_user_from_token),
    book_service: AbstractBookService = Depends(get_book_service),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only supports .pdf files",
        )

    content = await file.read()
    file_hash = hash_bytes(data=content)
    title = file.filename.split(".pdf")[0]
    try:
        book = book_service.create_processing_book(
            user_id=current_user.id,
            title=title,
            original_filename=file.filename,
            file_hash=file_hash,
            page_count=0,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to create book: %s", e)
        raise HTTPException(status_code=500, detail="Failed to create book") from e

    background_tasks.add_task(
        process_book_ingestion,
        book.id,
        current_user.id,
        content,
        file.filename,
    )

    return APIResponse(
        response=ResponseType.SUCCESS,
        message={"book_id": book.id, "status": book.status.value},
    )


@books.get("/books", response_model=APIResponse)
def list_books(
    current_user: User = Depends(authenticate_user_from_token),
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
    current_user: User = Depends(authenticate_user_from_token),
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
    current_user: User = Depends(authenticate_user_from_token),
    book_service: AbstractBookService = Depends(get_book_service),
):
    book = book_service.rename_book(
        book_id=book_id, user_id=current_user.id, title=payload.title
    )
    return APIResponse(
        response=ResponseType.SUCCESS, message={"book": book_to_dict(book)}
    )


@books.delete("/books/{book_id}", response_model=APIResponse)
def delete_book(
    book_id: int,
    current_user: User = Depends(authenticate_user_from_token),
    book_service: AbstractBookService = Depends(get_book_service),
):
    book_service.delete_book(book_id=book_id, user_id=current_user.id)
    return APIResponse(
        response=ResponseType.SUCCESS,
        message={"deleted": True, "book_id": book_id},
    )
