from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.vectorstores import VectorStore
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_postgres import PGVector

from src.core.constants import settings
from src.factory.abstract_factory import AbstractLLMProviderFactory
from src.interface.ai_service import AbstractAIService
from src.services.openai_service import OpenAIService


class OpenAIProviderFactory(AbstractLLMProviderFactory):
    def create_ai_service(self) -> AbstractAIService:
        return OpenAIService()

    def create_embeddings(self) -> Embeddings:
        return OpenAIEmbeddings(
            model=settings.OPENAI_EMBEDDING_MODEL, api_key=settings.OPENAI_API_KEY
        )

    def create_vector_store(self, connection: str) -> VectorStore:
        return PGVector(
            embeddings=self.create_embeddings(),
            collection_name="uploaded_documents",
            connection=connection,
            use_jsonb=True,
        )

    def create_llm(self) -> BaseChatModel:
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=0,
            api_key=settings.OPENAI_API_KEY,
            stream_usage=True,
        )
