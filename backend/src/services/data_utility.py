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
    text_splitter: RecursiveCharacterTextSplitter,
) -> list[Document]:
    """Parses text from a PDF file's binary content, creates document objects,
    and splits them into smaller, embeddable chunks.

    Args:
        content: The raw binary data (Bytes) of the PDF file.
        filename: The name of the file to be used as the 'source' in the document metadata.
        user_id: currently logged in user's id

    Returns:
        A list of chunked Document objects ready for embedding and storage.
    """
    pdf_hash = hash_bytes(data=content)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_pdf_file:
        temp_pdf_file.write(content)
        temp_pdf_filepath = temp_pdf_file.name

    try:
        loader = PyMuPDFLoader(temp_pdf_filepath)
        documents = loader.load()

        for doc in documents:
            doc.metadata["hash"] = pdf_hash
            doc.metadata["source"] = filename
            doc.metadata["user_id"] = user_id

        chunked_documents = text_splitter.split_documents(documents)
        return chunked_documents
    except Exception as e:
        logger.error(f"Error {e}")
        return
    finally:
        if os.path.exists(temp_pdf_filepath):
            os.remove(temp_pdf_filepath)
