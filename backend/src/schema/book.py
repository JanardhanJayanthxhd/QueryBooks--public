from pydantic import BaseModel, Field


class BookRenameRequest(BaseModel):
    title: str = Field(min_length=1)
