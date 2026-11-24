import time

from fastapi import APIRouter, Depends

from src.core.constants import ResponseType
from src.core.jwt_utility import authenticate_user_from_token
from src.core.log import get_logger
from src.core.utility import get_elapsed_time_till_now_in_ms
from src.exceptions.chat import ChatQueryException
from src.factory import get_ai_service
from src.interface.ai_service import AbstractAIService
from src.models.user import User
from src.schema.ai import ChatRequest
from src.schema.response import APIResponse

chat = APIRouter()
logger = get_logger(__name__)


@chat.post("/chat", response_model=APIResponse)
async def search_from_db(
    request: ChatRequest,
    current_user: User = Depends(authenticate_user_from_token),
    ai_service: AbstractAIService = Depends(get_ai_service),
):
    """Performs a per-book chat query using RAG and request-provided history."""
    start_time: float = time.perf_counter()
    logger.info("CURRENT USER EMAIL: %s", current_user.email)
    try:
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
    except Exception as e:
        logger.exception("Chat query failed: %s", e)
        raise ChatQueryException() from e
