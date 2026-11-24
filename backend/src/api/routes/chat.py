import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.core.constants import ResponseType
from src.core.database import get_db
from src.core.jwt_utility import authenticate_user_from_token
from src.core.log import get_logger
from src.core.utility import get_elapsed_time_till_now_in_ms
from src.exceptions.base import BaseAppException
from src.exceptions.chat import ChatQueryException
from src.factory import get_ai_service
from src.interface.ai_service import AbstractAIService
from src.interface.book_service import AbstractBookService
from src.models.user import User
from src.repository.book_repo import BookRepository
from src.repository.data_repo import DataRepository
from src.schema.ai import ChatRequest
from src.schema.response import APIResponse
from src.services.book_service import BookService
from src.services.data_service import DataService

chat = APIRouter()
logger = get_logger(__name__)


def get_book_service(db: Session = Depends(get_db)) -> AbstractBookService:
    return BookService(
        repo=BookRepository(session=db), data_service=DataService(repo=DataRepository())
    )


@chat.post("/chat", response_model=APIResponse)
async def search_from_db(
    request: ChatRequest,
    current_user: User = Depends(authenticate_user_from_token),
    ai_service: AbstractAIService = Depends(get_ai_service),
    book_service: AbstractBookService = Depends(get_book_service),
):
    """Performs a per-book chat query using RAG and request-provided history."""
    start_time: float = time.perf_counter()
    logger.info("CURRENT USER EMAIL: %s", current_user.email)
    try:
        book_service.get_book(book_id=request.book_id, user_id=current_user.id)
        result, token_cost, sources = ai_service.chat(
            query=request.query,
            user_id=current_user.id,
            book_id=request.book_id,
            history=request.history,
        )
        return APIResponse(
            response=ResponseType.SUCCESS,
            message={
                "response time": f"{get_elapsed_time_till_now_in_ms(start_time=start_time):.0f}ms",
                "token cost": token_cost,
                "answer": result,
                "sources": sources,
            },
        )
    except (HTTPException, BaseAppException):
        raise
    except Exception as e:
        logger.exception("Chat query failed: %s", e)
        raise ChatQueryException() from e
