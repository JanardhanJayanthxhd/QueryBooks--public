from pydantic import BaseModel, Field


class Query(BaseModel):
    """Pydantic model for representing a user query.

    Attributes:
        query (str): The search string or question provided by the user. Must not be empty.
    """

    query: str = Field(min_length=3)
