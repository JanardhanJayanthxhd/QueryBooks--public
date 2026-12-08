from enum import Enum
from pathlib import Path
from typing import Literal, Self

import redis
from dotenv import load_dotenv
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings

from src.core.singleton import Singleton

load_dotenv(dotenv_path=Path(__file__).parent.parent.parent / ".env")


# General
class ResponseType(Enum):
    SUCCESS = "success"
    ERROR = "error"


class Settings(BaseSettings, metaclass=Singleton):
    """Application global configuration settings.

    Responsible for reading environment variables from `.env` and presenting them
    in a typed, structured, and validated form. Applies Singleton pattern to prevent
    multiple parsing overheads.

    Attributes:
        LLM_NAME (str | None): Auto-resolving name for the active LLM.
        POSTGRESQL_DB_NAME (str): Name of the Postgres database.
        POSTGRESQL_PORT (str): Port connecting the Postgres server.
        POSTGRESQL_PWD (str): Secret password for the database context.
        POSTGRESQL_HOST (str): Host identifier for the database.
        JWT_SECRET_KEY (str): Safe signing key for token verification.
        LLM_PROVIDER (Literal["openai", "ollama"]): System provider target.
        TOP_K (int): Number of matching chunks retrieved for a chat query.
    """

    # required
    POSTGRESQL_DB_NAME: str = Field(alias="POSTGRESQL_DB_NAME")
    POSTGRESQL_PORT: str = Field(alias="POSTGRESQL_PORT")
    POSTGRESQL_PWD: str = Field(alias="POSTGRESQL_PWD")
    POSTGRESQL_HOST: str = Field(alias="POSTGRESQL_HOST")
    JWT_SECRET_KEY: str = Field(default="the-secret-key", alias="JWT_SECRET_KEY")
    FE_URL: str | list[str] = Field(alias="FE_URL")
    STORAGE_DIR: Path = Field(default=Path("./storage"), alias="STORAGE_DIR")
    # OAUTH
    GOOGLE_CLIENT_ID: str = Field(min_length=1, alias="GOOGLE_CLIENT_ID")
    GOOGLE_CLIENT_SECRET: str = Field(min_length=1, alias="GOOGLE_CLIENT_SECRET")
    GOOGLE_REDIRECT_URI: str = Field(min_length=1, alias="GOOGLE_REDIRECT_URI")
    GITHUB_CLIENT_ID: str = Field(alias="GITHUB_CLIENT_ID")
    GITHUB_CLIENT_SECRET: str = Field(alias="GITHUB_CLIENT_SECRET")
    GITHUB_REDIRECT_URI: str = Field(alias="GITHUB_REDIRECT_URI")
    OAUTH_STATE_SECRET_KEY: str = Field(min_length=1, alias="OAUTH_STATE_SECRET_KEY")
    SESSION_COOKIE_SECURE: bool = Field(default=True, alias="SESSION_COOKIE_SECURE")
    SESSION_COOKIE_SAMESITE: Literal["lax", "strict", "none"] = Field(
        default="lax", alias="SESSION_COOKIE_SAMESITE"
    )
    SESSION_LIFETIME_SECONDS: int = Field(
        default=604800, gt=0, alias="SESSION_LIFETIME_SECONDS"
    )

    # LLM
    LLM_PROVIDER: Literal["openai", "ollama"] = Field(alias="LLM_PROVIDER")
    TOP_K: int = Field(default=5, gt=0, alias="TOP_K")

    # openi
    OPENAI_API_KEY: str | None = Field(alias="OPENAI_API_KEY")
    OPENAI_MODEL: str | None = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")
    OPENAI_EMBEDDING_MODEL: str | None = Field(
        default="text-embedding-large-3", alias="OPENAI_EMBEDDING_MODEL"
    )

    # ollama
    OLLAMA_MODEL: str = Field(alias="OLLAMA_MODEL")
    OLLAMA_EMBEDDING_MODEL: str = Field(alias="OLLAMA_EMBEDDING_MODEL")
    OLLAMA_BASE_URL: str = Field(alias="OLLAMA_BASE_URL")

    # redis cache (Redis-only caching; failures must not break chat)
    REDIS_HOST: str = Field(alias="REDIS_HOST")
    REDIS_PORT: int = Field(alias="REDIS_PORT")
    REDIS_DB: int = Field(alias="REDIS_DB")
    REDIS_PASSWORD: str = Field(alias="REDIS_PASSWORD")

    LLM_NAME: str | None = None

    @model_validator(mode="after")
    def check_for_multiple_fe_endpoints(self) -> Self:
        if "," in self.FE_URL:
            self.FE_URL = self.FE_URL.split(",")
        return self

    @model_validator(mode="after")
    def check_required_attributes(self) -> Self:
        if self.SESSION_COOKIE_SAMESITE == "none" and not self.SESSION_COOKIE_SECURE:
            raise ValueError("SESSION_COOKIE_SAMESITE=none requires secure cookies")

        if self.LLM_PROVIDER == "openai":
            missing = [
                k
                for k in ["OPENAI_API_KEY", "OPENAI_MODEL", "OPENAI_EMBEDDING_MODEL"]
                if not getattr(self, k)
            ]
            self.LLM_NAME = self.OPENAI_MODEL
        elif self.LLM_PROVIDER == "ollama":
            missing = [
                k
                for k in ["OLLAMA_MODEL", "OLLAMA_EMBEDDING_MODEL"]
                if not getattr(self, k)
            ]
            self.LLM_NAME = self.OLLAMA_MODEL
        else:
            from src.exceptions.config import UnsupportedLLMProviderException

            raise UnsupportedLLMProviderException()

        if missing:
            raise ValueError("Attribute missing error ")

        return self

    class Config:
        env_file = "../../.env"
        env_file_encoding = "utf-8"


settings = Settings()

redis_client: redis.Redis = redis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    db=settings.REDIS_DB,
    password=settings.REDIS_PASSWORD or None,
    decode_responses=True,
    socket_connect_timeout=0.5,
    socket_timeout=0.5,
)

# Defaults
CONNECTION: str = f"postgresql+psycopg://postgres:{settings.POSTGRESQL_PWD}@{settings.POSTGRESQL_HOST}:{settings.POSTGRESQL_PORT}/{settings.POSTGRESQL_DB_NAME}"
PROCRASTINATE_CONNECTION: str = f"postgresql://postgres:{settings.POSTGRESQL_PWD}@{settings.POSTGRESQL_HOST}:{settings.POSTGRESQL_PORT}/{settings.POSTGRESQL_DB_NAME}"
CHUNK_SIZE: int = 1000
CHUNK_OVERLAP: int = 200
EMBED_BATCH_SIZE: int = 32

# update this based on model used and its cost.
MODEL_COST_PER_MILLION_TOKENS: dict[str, dict[str, float]] = {
    "gpt-4o-mini": {"i": 0.15, "o": 0.60},
}
