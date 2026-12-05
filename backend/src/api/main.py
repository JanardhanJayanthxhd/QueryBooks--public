import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.sessions import SessionMiddleware

from src.api.routes import auth, books, chat, data, user
from src.core.config import lifespan
from src.core.constants import settings
from src.core.log import get_logger, setup_logging
from src.exceptions.base import BaseAppException

setup_logging()
logger = get_logger(__name__)
app = FastAPI(lifespan=lifespan)
app.include_router(auth.auth)
app.include_router(user.user)
app.include_router(data.data)
app.include_router(books.books)
app.include_router(chat.chat)

origins = [
    settings.FE_URL,
]

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.OAUTH_STATE_SECRET_KEY,
    session_cookie="querybooks_oauth_state",
    max_age=600,
    same_site="lax",
    https_only=settings.SESSION_COOKIE_SECURE,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(BaseAppException)
async def app_exception_handler(request: Request, exec: BaseAppException):
    """Global exception handler converting BaseAppException derivatives into consistent HTTP JSON payloads.

    Args:
        request (Request): The incoming FastApi request object.
        exec (BaseAppException): The caught application-specific exception.

    Returns:
        JSONResponse: An HTTP response populated with the exception's internal error code and message.
    """
    return JSONResponse(
        status_code=exec.status_code,
        content={"error": exec.error_code, "message": exec.message},
    )


@app.get("/")
async def hw():
    """Health check endpoint to verify server status.

    Returns:
        dict: A simple static JSON greeting.
    """
    logger.info("Hi from /!")
    return {"jello": "world"}


# TO RUN LOCALLY
if __name__ == "__main__":
    uvicorn.run(app=app, port=5002, host="0.0.0.0", reload=True)
