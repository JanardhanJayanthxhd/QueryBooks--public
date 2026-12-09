from pathlib import Path

from langchain_community.document_loaders import PyMuPDFLoader
from langchain_core.documents import Document

from src.interface.data_repo import AbstractDataRepo
from src.interface.data_service import AbstractDataService


class DataService(AbstractDataService):
    """Business logic service for ingesting PDF content as embeddings."""

    def __init__(self, repo: AbstractDataRepo) -> None:
        self.repo = repo

    def delete_book_embeddings(
        self, book_id: int, user_id: int | None = None
    ) -> None:
        self.repo.delete_documents_by_book_id(book_id=book_id, user_id=user_id)

    def delete_user_embeddings(self, user_id: int) -> None:
        self.repo.delete_documents_by_user_id(user_id=user_id)

    def write_file_bytes(self, destination_path: Path, file_bytes: bytes) -> None:
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        destination_path.write_bytes(file_bytes)

    def load_pdf_document(self, file_path: str) -> list[Document]:
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"PDF file not found in durable storage: {path}")

        loader = PyMuPDFLoader(str(path), mode="page")
        return [
            document
            for document in loader.load()
            if document.page_content and document.page_content.strip()
        ]

    def split_documents(self, documents: list[Document]) -> list[Document]:
        return self.repo.text_splitter.split_documents(documents)

    def add_documents(self, documents: list[Document]) -> None:
        self.repo.add_documents(documents)

    def count_book_embeddings(
        self, book_id: int, user_id: int | None = None
    ) -> int:
        return self.repo.count_book_embeddings(book_id=book_id, user_id=user_id)

    def count_books_embeddings(
        self, book_ids: list[int], user_id: int | None = None
    ) -> dict[int, int]:
        return self.repo.count_books_embeddings(book_ids=book_ids, user_id=user_id)
