from abc import ABC, abstractmethod

from src.models.book import Book


class AbstractBookRepo(ABC):
    @abstractmethod
    def create_book(self, book: Book) -> Book:
        pass

    @abstractmethod
    def get_book_by_id(self, book_id: int, user_id: int) -> Book | None:
        pass

    @abstractmethod
    def get_book_by_hash(self, file_hash: str, user_id: int) -> Book | None:
        pass

    @abstractmethod
    def list_books_for_user(self, user_id: int) -> list[Book]:
        pass

    @abstractmethod
    def update_book(self, book: Book) -> Book:
        pass

    @abstractmethod
    def delete_book(self, book: Book) -> None:
        pass
