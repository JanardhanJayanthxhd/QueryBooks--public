import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class BookRenameRequest(BaseModel):
    title: str = Field(min_length=1)


class IngestionJobOut(BaseModel):
    id: uuid.UUID
    book_id: int
    status: str
    error: str | None = None
    updated_at: datetime


class BookStatusResponse(BaseModel):
    id: int
    user_id: int
    title: str
    original_filename: str
    file_hash: str
    page_count: int | None = None
    chunk_count: int | None = None
    status: str
    created_at: datetime | None = None
    embeddings_count: int = 0
    job: IngestionJobOut | None = None

