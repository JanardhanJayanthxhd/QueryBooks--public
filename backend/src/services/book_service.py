from fastapi import HTTPException, status

from src.core.log import get_logger
from src.interface.book_repo import AbstractBookRepo
from src.interface.book_service import AbstractBookService
from src.interface.data_service import AbstractDataService
from src.models.book import Book, BookUploadStatus
from src.models.job import JobStatus
from src.services.cache_service import RedisChatCacheService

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
        file_path: str,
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
            file_path=file_path,
            page_count=0,
            chunk_count=0,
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

    def delete_book(self, book_id: int, user_id: int) -> bool:
        book = self.get_book(book_id=book_id, user_id=user_id)
        book.status = BookUploadStatus.DELETING
        cleanup_can_start = True
        for job in book.jobs:
            if job.status in (JobStatus.QUEUED.value, JobStatus.RUNNING.value):
                job.status = JobStatus.CANCEL_REQUESTED.value
                cleanup_can_start = False
        self.cache_service.delete_book_cache(user_id=user_id, book_id=book.id)
        self.repo.update_book(book)
        return cleanup_can_start
