from unittest.mock import MagicMock, patch

from fastapi import status
from langchain_core.documents import Document
import pytest


class TestChatEndpoint:
    """Tests for per-book chat endpoint with RAG"""

    def test_chat_query_success(self, client, auth_headers, test_user):
        """Test successful chat query with RAG"""
        from src.api.main import app
        from src.api.routes.chat import get_book_service
        from src.factory import get_ai_service

        mock_book_svc = MagicMock()
        mock_book_svc.get_book.return_value = MagicMock()
        mock_ai_svc = MagicMock()
        mock_ai_svc.chat.return_value = (
            "Based on your documents, the answer is...",
            "0.001",
            [{"page": 1, "source": "test.pdf", "book_id": 1}],
        )
        app.dependency_overrides[get_book_service] = lambda: mock_book_svc
        app.dependency_overrides[get_ai_service] = lambda: mock_ai_svc

        query_data = {"query": "What does my document say?", "book_id": 1, "history": []}
        response = client.post("/chat", json=query_data, headers=auth_headers)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["response"] == "success"
        assert data["message"]["answer"] == "Based on your documents, the answer is..."
        assert "token cost" in data["message"]
        assert "response time" in data["message"]
        assert data["message"]["sources"][0]["page"] == 1
        mock_book_svc.get_book.assert_called_once_with(book_id=1, user_id=test_user.id)

    def test_chat_query_uses_request_history(self, client, auth_headers):
        """Test chat query forwards book_id and history to AI service"""
        from src.api.main import app
        from src.api.routes.chat import get_book_service
        from src.factory import get_ai_service

        mock_book_svc = MagicMock()
        mock_book_svc.get_book.return_value = MagicMock()
        mock_ai_svc = MagicMock()
        mock_ai_svc.chat.return_value = ("Answer", "0.001", [])
        app.dependency_overrides[get_book_service] = lambda: mock_book_svc
        app.dependency_overrides[get_ai_service] = lambda: mock_ai_svc

        query_data = {
            "query": "Follow up question",
            "book_id": 42,
            "history": [
                {"role": "user", "content": "Hi"},
                {"role": "assistant", "content": "Hello"},
            ],
        }
        response = client.post("/chat", json=query_data, headers=auth_headers)

        assert response.status_code == status.HTTP_200_OK
        mock_ai_svc.chat.assert_called_once()
        kwargs = mock_ai_svc.chat.call_args.kwargs
        assert kwargs["book_id"] == 42
        assert len(kwargs["history"]) == 2

    def test_chat_query_without_auth_fails(self, client):
        """Test chat query without authentication"""
        query_data = {"query": "Test query", "book_id": 1, "history": []}
        response = client.post("/chat", json=query_data)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_chat_query_missing_fields(self, client, auth_headers):
        """Test chat query without required fields"""
        response = client.post("/chat", json={"query": "hi"}, headers=auth_headers)

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_chat_query_rag_error(self, client, auth_headers):
        """Test chat query when AI service fails"""
        from src.api.main import app
        from src.api.routes.chat import get_book_service
        from src.factory import get_ai_service

        mock_book_svc = MagicMock()
        mock_book_svc.get_book.return_value = MagicMock()
        mock_ai_svc = MagicMock()
        mock_ai_svc.chat.side_effect = Exception("RAG error")
        app.dependency_overrides[get_book_service] = lambda: mock_book_svc
        app.dependency_overrides[get_ai_service] = lambda: mock_ai_svc

        query_data = {"query": "Test query", "book_id": 1, "history": []}
        response = client.post("/chat", json=query_data, headers=auth_headers)

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "Error while chatting with AI" in response.json()["message"]

    def test_chat_query_returns_sources(self, client, auth_headers):
        """Test chat query includes sources with page numbers"""
        from src.api.main import app
        from src.api.routes.chat import get_book_service
        from src.factory import get_ai_service

        mock_book_svc = MagicMock()
        mock_book_svc.get_book.return_value = MagicMock()
        sources = [{"page": 3, "source": "book.pdf", "book_id": 7}]
        mock_ai_svc = MagicMock()
        mock_ai_svc.chat.return_value = ("Answer", "0.02", sources)
        app.dependency_overrides[get_book_service] = lambda: mock_book_svc
        app.dependency_overrides[get_ai_service] = lambda: mock_ai_svc

        query_data = {"query": "Summarize", "book_id": 7, "history": []}
        response = client.post("/chat", json=query_data, headers=auth_headers)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["message"]["sources"] == sources
        assert float(data["message"]["token cost"]) > 0
        mock_book_svc.get_book.assert_called_once_with(book_id=7, user_id=1)


class TestRAGChainFunctions:
    """Tests for RAG chain utility functions"""

    @patch("src.services.ai_utility.get_provider_factory")
    def test_contextualized_retrieval_without_history(self, mock_get_factory):
        """Test document retrieval without chat history"""
        from src.services.ai_utility import contextualized_retrival

        mock_docs = [
            Document(
                page_content="Test content",
                metadata={"title": "Test Doc", "user_id": 1},
            )
        ]

        mock_store = MagicMock()
        mock_store.similarity_search = MagicMock(return_value=mock_docs)
        mock_get_factory.return_value.create_vector_store.return_value = mock_store

        input_dict = {
            "question": "What is this?",
            "chat_history": [],
            "user_id": 1,
            "book_id": 9,
        }

        result = contextualized_retrival(input_dict)

        # Should return documents
        assert len(result) > 0
        # Should search with original question when no history
        mock_store.similarity_search.assert_called_once()

    @patch("src.services.ai_utility.get_contextualize_rag_chain")
    @patch("src.services.ai_utility.get_provider_factory")
    def test_contextualized_retrieval_with_history(
        self, mock_get_factory, mock_contextualize_chain, monkeypatch
    ):
        """Test document retrieval with chat history reformulates question"""
        from langchain_core.messages import AIMessage, HumanMessage
        from src.services.ai_utility import contextualized_retrival, settings

        mock_docs = [Document(page_content="Content", metadata={"user_id": 1})]

        mock_store = MagicMock()
        mock_store.similarity_search = MagicMock(return_value=mock_docs)
        mock_get_factory.return_value.create_vector_store.return_value = mock_store

        mock_chain = MagicMock()
        mock_chain.invoke = MagicMock(return_value="Reformulated question")
        mock_contextualize_chain.return_value = mock_chain
        monkeypatch.setattr(settings, "TOP_K", 7)

        input_dict = {
            "question": "What about that?",
            "chat_history": [
                HumanMessage(content="Tell me about X"),
                AIMessage(content="X is..."),
            ],
            "user_id": 1,
            "book_id": 9,
        }

        result = contextualized_retrival(input_dict)

        # Should call contextualize chain when history exists
        mock_chain.invoke.assert_called_once()
        mock_store.similarity_search.assert_called_once_with(
            query="Reformulated question",
            k=7,
            filter={"user_id": 1, "book_id": 9},
        )
        assert len(result) > 0

    def test_format_docs(self):
        """Test document formatting for LLM"""
        from src.services.ai_utility import format_docs

        docs = [
            Document(
                page_content="First document content", metadata={"title": "Doc 1"}
            ),
            Document(
                page_content="Second document content", metadata={"title": "Doc 2"}
            ),
        ]

        formatted = format_docs(docs)

        # Check formatting includes metadata and content
        assert "DOCUMENT 1" in formatted
        assert "DOCUMENT 2" in formatted
        assert "Metadata Title: Doc 1" in formatted
        assert "Metadata Title: Doc 2" in formatted
        assert "First document content" in formatted
        assert "Second document content" in formatted

    def test_format_docs_unknown_title(self):
        """Test document formatting with missing title metadata"""
        from src.services.ai_utility import format_docs

        docs = [Document(page_content="Content without title", metadata={})]

        formatted = format_docs(docs)

        # Should handle missing title gracefully
        assert "Unknown Title" in formatted
        assert "Content without title" in formatted

    @patch("src.services.ai_utility.get_provider_factory")
    def test_contextualized_retrieval_user_filter(self, mock_get_factory):
        """Test that retrieval filters by both user_id and book_id."""
        from src.services.ai_utility import contextualized_retrival

        mock_docs = [
            Document(
                page_content="Book doc",
                metadata={"user_id": 123, "book_id": 9},
            )
        ]

        mock_store = MagicMock()
        mock_store.similarity_search = MagicMock(return_value=mock_docs)
        mock_get_factory.return_value.create_vector_store.return_value = mock_store

        input_dict = {
            "question": "My documents",
            "chat_history": [],
            "user_id": 123,
            "book_id": 9,
        }
        contextualized_retrival(input_dict)
        call_kwargs = mock_store.similarity_search.call_args.kwargs
        assert call_kwargs["filter"] == {"user_id": 123, "book_id": 9}

    @patch("src.services.ai_utility.get_provider_factory")
    def test_contextualized_retrieval_requires_book_id(self, mock_get_factory):
        """Test retrieval does not fall back to searching across a user's books."""
        from src.services.ai_utility import contextualized_retrival

        with pytest.raises(ValueError, match="user_id and book_id are required"):
            contextualized_retrival(
                {"question": "My documents", "chat_history": [], "user_id": 123}
            )

        mock_get_factory.assert_not_called()

    @patch("src.services.ai_utility.get_provider_factory")
    def test_contextualized_retrieval_requires_user_id(self, mock_get_factory):
        """Test retrieval requires a user ID to scope its vector search."""
        from src.services.ai_utility import contextualized_retrival

        with pytest.raises(ValueError, match="user_id and book_id are required"):
            contextualized_retrival(
                {"question": "My documents", "chat_history": [], "book_id": 9}
            )

        mock_get_factory.assert_not_called()
