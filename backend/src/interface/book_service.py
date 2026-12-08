from abc import ABC, abstractmethod

from src.models.book import Book


class AbstractBookService(ABC):
    @abstractmethod
    def create_processing_book(
        self,
        user_id: int,
        title: str,
        original_filename: str,
        file_hash: str,
        file_path: str,
    ) -> Book:
        pass

    @abstractmethod
    def list_books(self, user_id: int) -> list[Book]:
        pass

    @abstractmethod
    def get_book(self, book_id: int, user_id: int) -> Book:
        pass

    @abstractmethod
    def rename_book(self, book_id: int, user_id: int, title: str) -> Book:
        pass

    @abstractmethod
    def delete_book(self, book_id: int, user_id: int) -> bool:
        pass
