from pathlib import Path

from langchain_community.document_loaders import PyMuPDFLoader
from langchain_core.documents import Document

from src.core.log import get_logger
from src.core.utility import hash_bytes
from src.interface.data_repo import AbstractDataRepo
from src.interface.data_service import AbstractDataService
from src.services.data_utility import get_documents_from_file_content

logger = get_logger(__name__)


class DataService(AbstractDataService):
    """Business logic service for ingesting PDF content as embeddings."""

    def __init__(self, repo: AbstractDataRepo) -> None:
        self.repo = repo

    def add_pdf_as_embedding(
        self, content: bytes, filename: str, user_id: int, book_id: int | None = None
    ) -> tuple[str, int, int]:
        """Process PDF bytes and store embeddings.

        Returns a tuple of (status_message, page_count, chunk_count).
        """
        file_hash = hash_bytes(data=content)
        # For book-scoped ingestion, dedupe is handled at Book row level.
        if book_id is None and self.repo.check_existing_hash(
            hash=file_hash, user_id=user_id
        ):
            return f"File - {filename} - already exists", 0, 0

        documents, page_count = get_documents_from_file_content(
            content=content,
            filename=filename,
            user_id=user_id,
            book_id=book_id if book_id is not None else -1,
            text_splitter=self.repo.text_splitter,
        )
        if documents:
            self.repo.add_documents(documents)
        chunk_count = len(documents)
        logger.info("Added %s chunks for file %s", chunk_count, filename)
        return f"File - {filename} - added successfully", page_count, chunk_count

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
