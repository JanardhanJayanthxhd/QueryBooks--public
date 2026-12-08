import json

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

    @property
    def vector_store(self):
        """Returns an instance of the Vector Store"""
        return get_provider_factory().create_vector_store(self.__connection)

    @property
    def text_splitter(self):
        """Create a document chunker for PDF content."""
        return RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""],
        )

    def check_existing_hash(self, hash: str, user_id: int) -> bool:
        """Check whether a document hash already exists for a user in the vector store."""
        pg_connection = self.__connection.replace(
            "postgresql+psycopg://", "postgresql://"
        )
        try:
            with psycopg.connect(pg_connection) as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT e.id
                    FROM langchain_pg_embedding e
                    WHERE e.cmetadata->>'hash' = %s
                      AND (e.cmetadata->>'user_id')::int = %s
                    """,
                    (hash, user_id),
                )
                results = cur.fetchall()
                return len(results) > 0
        except Exception:
            logger.exception("Error while checking existing hash")
            return False

    def add_documents(self, documents: list[Document]):
        """Append parsed LangChain documents to the vector store."""
        self.vector_store.add_documents(documents)

    def delete_documents_by_book_id(
        self, book_id: int, user_id: int | None = None
    ) -> None:
        """Delete all vector chunks associated with a book for a user."""
        pg_connection = self.__connection.replace(
            "postgresql+psycopg://", "postgresql://"
        )
        try:
            with psycopg.connect(pg_connection) as conn, conn.cursor() as cur:
                metadata_filter = {"book_id": book_id}
                if user_id is not None:
                    metadata_filter["user_id"] = user_id
                cur.execute(
                    """
                    DELETE FROM langchain_pg_embedding e
                    WHERE e.cmetadata @> %s::jsonb
                    """,
                    (json.dumps(metadata_filter),),
                )
                conn.commit()
        except Exception:
            logger.exception("Error while deleting book embeddings")
            raise

    def delete_documents_by_user_id(self, user_id: int) -> None:
        """Delete all vector chunks associated with a user."""
        pg_connection = self.__connection.replace(
            "postgresql+psycopg://", "postgresql://"
        )
        try:
            with psycopg.connect(pg_connection) as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    DELETE FROM langchain_pg_embedding
                    WHERE cmetadata @> %s::jsonb
                    """,
                    (f'{{"user_id": {user_id}}}',),
                )
                conn.commit()
        except Exception:
            logger.exception(
                "Error while deleting user embeddings for user_id=%s", user_id
            )
            raise

    def count_book_embeddings(
        self, book_id: int, user_id: int | None = None
    ) -> int:
        """Count vector chunks associated with a book."""
        pg_connection = self.__connection.replace(
            "postgresql+psycopg://", "postgresql://"
        )
        metadata_filter: dict[str, int] = {"book_id": book_id}
        if user_id is not None:
            metadata_filter["user_id"] = user_id
        try:
            with psycopg.connect(pg_connection) as conn, conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT COUNT(*)
                    FROM langchain_pg_embedding e
                    WHERE e.cmetadata @> %s::jsonb
                    """,
                    (json.dumps(metadata_filter),),
                )
                row = cur.fetchone()
                return int(row[0]) if row else 0
        except Exception:
            logger.exception(
                "Error while counting book embeddings for book_id=%s", book_id
            )
            return 0

    def count_books_embeddings(
        self, book_ids: list[int], user_id: int | None = None
    ) -> dict[int, int]:
        """Count vector chunks associated with multiple books in one query."""
        if not book_ids:
            return {}
        pg_connection = self.__connection.replace(
            "postgresql+psycopg://", "postgresql://"
        )
        book_id_strs = [str(bid) for bid in book_ids]
        try:
            with psycopg.connect(pg_connection) as conn, conn.cursor() as cur:
                if user_id is not None:
                    cur.execute(
                        """
                        SELECT (e.cmetadata->>'book_id')::int AS book_id, COUNT(*)
                        FROM langchain_pg_embedding e
                        WHERE e.cmetadata->>'book_id' = ANY(%s)
                          AND e.cmetadata @> %s::jsonb
                        GROUP BY (e.cmetadata->>'book_id')::int
                        """,
                        (book_id_strs, json.dumps({"user_id": user_id})),
                    )
                else:
                    cur.execute(
                        """
                        SELECT (e.cmetadata->>'book_id')::int AS book_id, COUNT(*)
                        FROM langchain_pg_embedding e
                        WHERE e.cmetadata->>'book_id' = ANY(%s)
                        GROUP BY (e.cmetadata->>'book_id')::int
                        """,
                        (book_id_strs,),
                    )
                return {int(row[0]): int(row[1]) for row in cur.fetchall()}
        except Exception:
            logger.exception("Error while batch-counting book embeddings")
            return {}
