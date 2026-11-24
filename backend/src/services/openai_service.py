from src.core.constants import settings
from src.core.log import get_logger
from src.services.ai_utility import (
    calculate_token_cost,
)
from src.services.base_ai_service import BaseAIService

logger = get_logger(__name__)


class OpenAIService(BaseAIService):
    """Concrete AI service instance targeting the OpenAI cloud platform via REST.

    Overrides the usage tracking method to calculate specific financial token costs
    associated with OpenAI usage properties.
    """

    def __init__(self) -> None:
        """Construct the OpenAI cloud service using predefined global constants."""
        super().__init__()

    def _get_token_cost(self, usage_metadata: dict | None) -> str:
        """Extract explicit OpenAI usage objects and calculate fractional dollar amounts.

        Args:
            usage_metadata (dict | None): The metadata payload appended to successful LLM queries.

        Returns:
            str: The computed financial string representing usage.
        """
        try:
            token_cost = calculate_token_cost(
                usage_metadata, model_name=settings.OPENAI_MODEL
            )
        except Exception as e:
            logger.info(f"Error occured while calculating token cost: {e}")
            token_cost = "Unable to calculate token cost"
        return token_cost
