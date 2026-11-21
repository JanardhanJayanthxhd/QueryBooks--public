from typing import LiteralString

import psycopg
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.core.constants import settings
from src.core.log import get_logger
from src.factory import get_provider_factory
from src.interface.data_repo import AbstractDataRepo

logger = get_logger(__name__)


class DataRepository(AbstractDataRepo):
    """Handles persistent data and embedding interactions for the RAG platform.

    Abstracts interactions with standard vector databases, managing connections,
    chunking documents, checking deduplication hashes, and committing vectors.
    """

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200) -> None:
        """Initialize configurations for processing and database connectivity.

        Args:
            chunk_size (int, optional): Max textual length of each vector payload. Defaults to 1000.
            chunk_overlap (int, optional): Characters to overlap between document chunks. Defaults to 200.
        """
        self.chunk_size: int = chunk_size
        self.chunk_overlap: int = chunk_overlap
        self.__connection: str = f"postgresql+psycopg://postgres:{settings.POSTGRESQL_PWD}@{settings.POSTGRESQL_HOST}:{settings.POSTGRESQL_PORT}/{settings.POSTGRESQL_DB_NAME}"

    def __get_filter_metadata_by_hash_sql_query(self) -> LiteralString:
        return """
            SELECT id, document, cmetadata
            FROM langchain_pg_embedding
            WHERE cmetadata->>'hash' = %s
        """

    @property
    def vector_store(self):
        """Returns an instance of the Vector Store"""
        return get_provider_factory().create_vector_store(self.__connection)

    @property
    def text_splitter(self):
        """Create a predefined document chunker using RecursiveCharacter strategies.

        Returns:
            RecursiveCharacterTextSplitter: Scaled for context windows defined in __init__.
        """
        return RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""],
        )

    def check_existing_hash(self, hash: str) -> bool:
        """Query pgvector directly using raw cursors to verify a document's presence.

        Uses explicit raw PostgreSQL queries to scan `langchain_pg_embedding` metadata,
        deduplicating inputs based on pre-calculated file content hashing.

        Args:
            hash (str): The target SHA digest string embedded in metadata.

        Returns:
            bool: True if the uploaded file signature already exists within the system's vector database.
        """
        pg_connection = self.__connection.replace(
            "postgresql+psycopg://", "postgresql://"
        )
        try:
            with psycopg.connect(pg_connection) as conn, conn.cursor() as cur:
                cur.execute(self.__get_filter_metadata_by_hash_sql_query(), (hash,))
                results = cur.fetchall()
                exists = len(results) > 0
                return exists
        except Exception as e:
            logger.error(f"Error: {e}")
            return False

    def add_documents(self, documents: list[Document]):
        """Append parsed LangChain documents to the overarching vector store instance.

        Args:
            documents (list[Document]): Pre-chunked documents containing metadata.
        """
        self.vector_store.add_documents(documents)
