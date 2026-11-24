import os
import tempfile

from langchain_community.document_loaders import PyMuPDFLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.core.log import get_logger
from src.core.utility import hash_bytes

logger = get_logger(__name__)


def get_documents_from_file_content(
    content: bytes,
    filename: str,
    user_id: int,
    book_id: int,
    text_splitter: RecursiveCharacterTextSplitter,
) -> tuple[list[Document], int]:
    """Parses text from a PDF file's binary content, creates document objects,
    and splits them into smaller, embeddable chunks.

    Returns:
        A tuple of (chunked_documents, page_count).
    """
    pdf_hash = hash_bytes(data=content)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf_file:
        temp_pdf_file.write(content)
        temp_pdf_filepath = temp_pdf_file.name

    try:
        loader = PyMuPDFLoader(temp_pdf_filepath)
        documents = loader.load()
        page_count = len(documents)

        for doc in documents:
            doc.metadata["hash"] = pdf_hash
            doc.metadata["source"] = filename
            doc.metadata["user_id"] = user_id
            doc.metadata["book_id"] = book_id
            doc.metadata["title"] = filename

        chunked_documents = text_splitter.split_documents(documents)
        return chunked_documents, page_count
    except Exception:
        logger.exception("Error while processing PDF content")
        raise
    finally:
        if os.path.exists(temp_pdf_filepath):
            os.remove(temp_pdf_filepath)
