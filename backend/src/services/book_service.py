from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.core.database import session_local
from src.core.log import get_logger
from src.interface.book_repo import AbstractBookRepo
from src.interface.book_service import AbstractBookService
from src.interface.data_service import AbstractDataService
from src.models.book import Book, BookUploadStatus
from src.repository.book_repo import BookRepository
from src.repository.data_repo import DataRepository
from src.services.cache_service import RedisChatCacheService
from src.services.data_service import DataService

logger = get_logger(__name__)


class BookService(AbstractBookService):
    def __init__(
        self,
        repo: AbstractBookRepo,
        data_service: AbstractDataService,
        cache_service: RedisChatCacheService | None = None,
    ) -> None:
        self.repo = repo
        self.data_service = data_service
        self.cache_service = cache_service or RedisChatCacheService()

    def create_processing_book(
        self,
        user_id: int,
        title: str,
        original_filename: str,
        file_hash: str,
        page_count: int | None = None,
    ) -> Book:
        existing = self.repo.get_book_by_hash(file_hash=file_hash, user_id=user_id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This book is already in your library.",
            )
        book = Book(
            user_id=user_id,
            title=title,
            original_filename=original_filename,
            file_hash=file_hash,
            page_count=page_count,
            chunk_count=None,
            status=BookUploadStatus.PROCESSING,
        )
        return self.repo.create_book(book)

    def list_books(self, user_id: int) -> list[Book]:
        return self.repo.list_books_for_user(user_id=user_id)

    def get_book(self, book_id: int, user_id: int) -> Book:
        book = self.repo.get_book_by_id(book_id=book_id, user_id=user_id)
        if not book:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Book not found"
            )
        return book

    def rename_book(self, book_id: int, user_id: int, title: str) -> Book:
        book = self.get_book(book_id=book_id, user_id=user_id)
        book.title = title
        return self.repo.update_book(book)

    def delete_book(self, book_id: int, user_id: int) -> None:
        book = self.get_book(book_id=book_id, user_id=user_id)
        # Delete chunks and cached chat responses first, then DB row
        self.data_service.delete_book_embeddings(book_id=book.id, user_id=user_id)
        self.cache_service.delete_book_cache(user_id=user_id, book_id=book.id)
        self.repo.delete_book(book)


def process_book_ingestion(
    book_id: int, user_id: int, content: bytes, filename: str
) -> None:
    """Background task: ingest PDF and update book status."""
    db: Session = session_local()
    try:
        book_repo = BookRepository(session=db)
        data_service = DataService(repo=DataRepository())
        book = book_repo.get_book_by_id(book_id=book_id, user_id=user_id)
        if not book:
            logger.error("Book %s not found during background ingestion", book_id)
            return
        try:
            _, page_count, chunk_count = data_service.add_pdf_as_embedding(
                content=content, filename=filename, user_id=user_id, book_id=book_id
            )
            book.page_count = page_count
            book.chunk_count = chunk_count
            book.status = BookUploadStatus.READY
            book_repo.update_book(book)
            logger.info("Book %s ingestion completed", book_id)
        except Exception:
            logger.exception("Book ingestion failed for book_id=%s", book_id)
            book.status = BookUploadStatus.FAILED
            book_repo.update_book(book)
    finally:
        db.close()
