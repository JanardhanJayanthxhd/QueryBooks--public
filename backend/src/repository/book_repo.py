from sqlalchemy.orm import Session

from src.interface.book_repo import AbstractBookRepo
from src.models.book import Book
from src.repository.utility import add_commit_refresh_db


class BookRepository(AbstractBookRepo):
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_book(self, book: Book) -> Book:
        add_commit_refresh_db(object=book, db=self.session)
        return book

    def get_book_by_id(self, book_id: int, user_id: int) -> Book | None:
        return (
            self.session.query(Book)
            .filter(Book.id == book_id, Book.user_id == user_id)
            .first()
        )

    def get_book_by_hash(self, file_hash: str, user_id: int) -> Book | None:
        return (
            self.session.query(Book)
            .filter(Book.file_hash == file_hash, Book.user_id == user_id)
            .first()
        )

    def list_books_for_user(self, user_id: int) -> list[Book]:
        return (
            self.session.query(Book)
            .filter(Book.user_id == user_id)
            .order_by(Book.created_at.desc(), Book.id.desc())
            .all()
        )

    def update_book(self, book: Book) -> Book:
        add_commit_refresh_db(object=book, db=self.session)
        return book

    def delete_book(self, book: Book) -> None:
        self.session.delete(book)
        self.session.commit()
