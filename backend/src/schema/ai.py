from pydantic import BaseModel, Field, HttpUrl


class Query(BaseModel):
    """Pydantic model for representing a user query.

    Attributes:
        query (str): The search string or question provided by the user. Must not be empty.
    """

    query: str = Field(min_length=1)


class WebLink(BaseModel):
    """Pydantic model for representing a web URL.

    Attributes:
        url (HttpUrl): A valid HTTP or HTTPS URL to process.
    """

    url: HttpUrl
