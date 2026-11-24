from src.interface.ai_service import AbstractAIService
from src.services.ai_utility import (
    build_chat_history_messages,
    generate_book_chat_response,
)


# Used as template: Template Method Design Pattern
class BaseAIService(AbstractAIService):
    def __init__(self) -> None:
        pass

    def chat(
        self, query: str, user_id: int, book_id: int, history: list | None = None
    ) -> tuple:
        chat_history = build_chat_history_messages(history)
        answer, usage_metadata, sources = generate_book_chat_response(
            query=query,
            user_id=user_id,
            book_id=book_id,
            chat_history=chat_history,
        )
        return answer, self._get_token_cost(usage_metadata=usage_metadata), sources

    def _get_token_cost(self, usage_metadata: dict | None):
        pass
