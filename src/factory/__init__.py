from src.core.constants import settings
from src.factory.abstract_factory import AbstractLLMProviderFactory
from src.factory.ollama_factory import OllamaProviderFactory
from src.factory.open_ai_factory import OpenAIProviderFactory
from src.interface.ai_service import AbstractAIService

_REGISTRY: dict[str, type[AbstractLLMProviderFactory]] = {
    "ollama": OllamaProviderFactory,
    "openai": OpenAIProviderFactory,
}


def get_provider_factory() -> AbstractLLMProviderFactory:
    cls = _REGISTRY.get(settings.LLM_PROVIDER)
    if not cls:
        raise ValueError(f"Unknown llm provider: {settings.LLM_PROVIDER}")
    return cls()


# to use with Fastapi's Depends() & tests
def get_ai_service() -> AbstractAIService:
    return get_provider_factory().create_ai_service()
