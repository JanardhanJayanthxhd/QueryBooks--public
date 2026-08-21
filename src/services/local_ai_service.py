from src.services.base_ai_service import BaseAIService


class LocalAIService(BaseAIService):
    """Concrete AI service implementation for handling local LLM endpoints.

    Designed to route interactions to locally hosted models (e.g., via Ollama)
    where token cost calculations are typically zero or intrinsically handled.
    """

    def __init__(self):
        """Construct the local LLM service and bypass token cost tracking."""
        super().__init__()
        self.__token_response: str = "cannot calculate token cost for local llm"

    def _get_token_cost(self, usage_metadata: dict | None):
        """Return a static string since local models do not incur explicit API charges.

        Args:
            usage_metadata (dict | None): Ignored parsing object.

        Returns:
            str: A static message detailing the inability to compute costs.
        """
        return self.__token_response
