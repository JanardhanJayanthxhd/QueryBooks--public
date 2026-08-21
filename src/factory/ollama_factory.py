from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.vectorstores import VectorStore
from langchain_ollama import ChatOllama
from langchain_ollama.embeddings import OllamaEmbeddings
from langchain_postgres import PGVector

from src.core.constants import settings
from src.factory.abstract_factory import AbstractLLMProviderFactory
from src.interface.ai_service import AbstractAIService
from src.services.local_ai_service import LocalAIService


class OllamaProviderFactory(AbstractLLMProviderFactory):
    def create_llm(self) -> BaseChatModel:
        return ChatOllama(
            model=settings.OLLAMA_MODEL,
            temperature=0,
            base_url=settings.OLLAMA_BASE_URL,
        )

    def create_vector_store(self, connection: str) -> VectorStore:
        return PGVector(
            embeddings=self.create_embeddings(),
            collection_name="local_uploaded_docs",
            connection=connection,
            use_jsonb=True,
        )

    def create_embeddings(self) -> Embeddings:
        return OllamaEmbeddings(
            model=settings.OLLAMA_EMBEDDING_MODEL, base_url=settings.OLLAMA_BASE_URL
        )

    def create_ai_service(self) -> AbstractAIService:
        return LocalAIService()
