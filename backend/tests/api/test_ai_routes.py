from unittest.mock import MagicMock, patch


class TestAIQueryUtils:
    """Tests for AI utility functions"""

    @patch("src.factory.open_ai_factory.ChatOpenAI")
    def test_get_agent_initialization(self, mock_chat_openai):
        """Test that OpenAIProviderFactory.create_llm initializes ChatOpenAI correctly"""
        from src.factory.open_ai_factory import OpenAIProviderFactory

        mock_instance = MagicMock()
        mock_chat_openai.return_value = mock_instance

        factory = OpenAIProviderFactory()
        agent = factory.create_llm()

        mock_chat_openai.assert_called_once()
        call_kwargs = mock_chat_openai.call_args.kwargs
        assert call_kwargs["model"] == "gpt-4o-mini"
        assert call_kwargs["temperature"] == 0
        assert call_kwargs["stream_usage"] is True

    def test_calculate_token_cost(self):
        """Test token cost calculation"""
        from src.services.ai_utility import calculate_token_cost

        token_usage = {"input_tokens": 1000, "output_tokens": 500}

        cost = calculate_token_cost(token_usage, model_name="gpt-4o-mini")

        # Cost should be a string representation of a decimal
        assert isinstance(cost, str)
        assert float(cost) > 0

    def test_clean_llm_output(self):
        """Test LLM output cleaning"""
        from src.core.utility import clean_llm_output

        dirty_text = "**Bold** text with *italics* and \\backslashes  extra   spaces"
        cleaned = clean_llm_output(dirty_text)

        # Check markdown and special chars are removed
        assert "**" not in cleaned
        assert "*" not in cleaned
        assert "\\" not in cleaned

        # Check extra whitespace is normalized
        assert "  " not in cleaned

    def test_update_history(self):
        """Test conversation history update"""
        from src.core.constants import HISTORY
        from src.services.ai_utility import update_history

        # Clear history
        HISTORY.clear()

        update_history("AI response", "User question")

        # History should contain both messages
        assert len(HISTORY) == 2
        assert HISTORY[0].content == "User question"
        assert HISTORY[1].content == "AI response"
