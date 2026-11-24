from src.core.constants import HISTORY
from src.interface.ai_service import AbstractAIService
from src.services.ai_utility import (
    clean_llm_output,
    get_conversational_rag_chain,
    update_history,
)


# Used as template: Template Method Design Pattern
class BaseAIService(AbstractAIService):
    def __init__(self) -> None:
        pass

    def chat(self, query: str, user_id: int) -> tuple:
        result = self._invoke_conv_rag_chain(query=query, user_id=user_id)
        cleaned_result = clean_llm_output(result.content)
        self._update_history(cleaned_result=cleaned_result, query=query)
        return cleaned_result, self._get_token_cost(
            usage_metadata=result.usage_metadata
        )

    def _update_history(self, cleaned_result: str, query: str):
        update_history(result=cleaned_result, query=query)

    def _invoke_conv_rag_chain(self, query: str, user_id: int):
        return get_conversational_rag_chain().invoke(
            {"question": query, "chat_history": HISTORY, "user_id": user_id}
        )

    def _get_token_cost(self, usage_metadata: dict | None):
        pass
