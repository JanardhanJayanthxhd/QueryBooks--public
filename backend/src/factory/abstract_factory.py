from abc import ABC, abstractmethod

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_core.vectorstores import VectorStore

from src.interface.ai_service import AbstractAIService

SUPPORTED_PROVIDERS = {"ollama", "openai"}


class AbstractLLMProviderFactory(ABC):
    @abstractmethod
    def create_llm(self) -> BaseChatModel:
        pass

    @abstractmethod
    def create_embeddings(self) -> Embeddings:
        pass

    @abstractmethod
    def create_vector_store(self, connection: str) -> VectorStore:
        pass

    @abstractmethod
    def create_ai_service(self) -> AbstractAIService:
        pass
