from src.core.utility import hash_bytes
from src.interface.data_repo import AbstractDataRepo
from src.interface.data_service import AbstractDataService
from src.services.data_utility import (
    get_documents_from_file_content,
)


class DataService(AbstractDataService):
    """Business logic service for ingesting unstructured text sources.

    Coordinates between loaders (Web, PDF) and the Database layer to format,
    clean, embed, and store distinct document components.
    """

    def __init__(self, repo: AbstractDataRepo) -> None:
        """Initialize the DataService with the required data repository.

        Args:
            repo (AbstractDataRepo): The abstract repository interface for data storage.
        """
        self.repo = repo

    def add_pdf_as_embedding(self, content: bytes, filename: str, user_id: int) -> str:
        """Checks if a file already exists in the vector store and, if not, processes
        the file contents, chunks the text, creates embeddings, and adds them to the database.

        Args:
            content (bytes): The raw binary data (Bytes) of the PDF file.
            filename (str): The name of the file, used as the unique identifier and source metadata.
            user_id (int): ID for currently logged in user from DB.

        Returns:
                  A string message indicating whether the file was successfully added or
                  if it already existed.
        """
        if self.repo.check_existing_hash(hash=hash_bytes(data=content)):
            return f"File - {filename} - already exists"
        documents = get_documents_from_file_content(
            content=content,
            filename=filename,
            user_id=user_id,
            text_splitter=self.repo.text_splitter,
        )
        self.repo.vector_store.add_documents(documents)
        return f"File - {filename} - added successfully"
