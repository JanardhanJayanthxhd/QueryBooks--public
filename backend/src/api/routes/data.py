from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from src.core.constants import ResponseType
from src.core.jwt_utility import authenticate_user_from_token
from src.core.log import get_logger
from src.exceptions.data import PDFUploadException
from src.interface.data_service import AbstractDataService
from src.interface.user_service import AbstractUserService
from src.models.user import User
from src.repository.data_repo import DataRepository
from src.schema.response import APIResponse
from src.services.data_service import DataService

data = APIRouter()
logger = get_logger(__name__)


def get_data_service() -> AbstractDataService:
    """Dependency provider configuring isolated repository bounds for Document embeddings.

    Returns:
        AbstractDataService: Intermediary logic unit for file conversion requests.
    """
    return DataService(repo=DataRepository())


@data.post("/data/upload_pdf", response_model=APIResponse)
async def upload_pdf_to_db(
    file: UploadFile = File(...),
    current_user: User = Depends(authenticate_user_from_token),
    data_service: AbstractUserService = Depends(get_data_service),
):
    """Uploads a PDF file and stores its content as embeddings in the vector database.

    Only accepts files with a '.pdf' extension. Reads the file content and
    calls the service layer to process and add the embeddings.

    Args:
        file (UploadFile): The uploaded fastApi multi-part file, restricted to PDFs.
        current_user (User, optional): Standardized injected payload describing User auth. Defaults to Depends(authenticate_user_from_token).
        data_service (AbstractUserService, optional): Database orchestrator for chunking actions. Defaults to Depends(get_data_service).

    Returns:
        APIResponse: Standardized response encapsulating DB insertion callback data.

    Raises:
        HTTPException: If the uploaded file type is unsupported.
        PDFUploadException: If an error occurs during file reading or embedding generation.
    """

    if not file.filename.endswith(".pdf"):
        message = "Only supports .pdf files"
        logger.error(message)
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=message
        )

    try:
        contents = await file.read()
        result = data_service.add_pdf_as_embedding(
            content=contents, filename=file.filename, user_id=current_user.id
        )
        if isinstance(result, tuple):
            file_add_response = result[0]
        else:
            file_add_response = result
        return APIResponse(
            response=ResponseType.SUCCESS,
            message={
                "db response": file_add_response,
            },
        )
    except Exception as e:
        logger.error(f"Error {e}")
        raise PDFUploadException() from e
