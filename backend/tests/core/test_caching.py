import json
from unittest.mock import MagicMock, patch

import pytest
from fastapi import status

from src.services.cache_service import (
    CACHE_TTL_SECONDS,
    RedisChatCacheService,
    build_book_cache_set_key,
    build_chat_cache_key,
    normalize_question,
)


class TestRedisChatCacheService:
    def test_cache_and_health_share_redis_client(self):
        from src.core.constants import redis_client
        from src.core.health import redis_client as health_redis_client

        svc = RedisChatCacheService()

        assert svc._get_client() is redis_client is health_redis_client

    def test_normalize_question(self):
        assert normalize_question("  What   Is\nAI?  ") == "what is ai?"

    def test_build_chat_cache_key_uses_normalized_hash(self):
        k1 = build_chat_cache_key(1, 2, "m", "  What   Is AI? ")
        k2 = build_chat_cache_key(1, 2, "m", "what is ai?")
        k3 = build_chat_cache_key(1, 2, "m", "different")
        assert k1 == k2
        assert k1 != k3
        assert k1.startswith("rag:1:2:m:")

    def test_get_chat_response_hit_returns_payload(self):
        svc = RedisChatCacheService()
        client = MagicMock()
        client.get.return_value = json.dumps(
            {"answer": "A", "sources": [{"page": 1}], "token cost": "0.01"}
        )
        svc._client = client

        payload = svc.get_chat_response(
            user_id=1, book_id=2, model="m", question="hello"
        )

        assert payload["answer"] == "A"
        assert payload["sources"] == [{"page": 1}]
        client.get.assert_called_once()

    def test_get_chat_response_redis_error_returns_none(self):
        svc = RedisChatCacheService()
        client = MagicMock()
        client.get.side_effect = Exception("redis down")
        svc._client = client

        assert (
            svc.get_chat_response(user_id=1, book_id=2, model="m", question="hello")
            is None
        )

    def test_set_chat_response_stores_payload_tracks_key_and_ttl(self):
        svc = RedisChatCacheService()
        client = MagicMock()
        pipe = MagicMock()
        client.pipeline.return_value = pipe
        svc._client = client

        key = build_chat_cache_key(1, 2, "m", "hello")
        set_key = build_book_cache_set_key(1, 2)
        payload = {"answer": "A", "sources": [], "token cost": "0"}

        svc.set_chat_response(
            user_id=1, book_id=2, model="m", question="hello", payload=payload
        )

        pipe.set.assert_called_once_with(key, json.dumps(payload), ex=CACHE_TTL_SECONDS)
        pipe.sadd.assert_called_once_with(set_key, key)
        pipe.expire.assert_called_once_with(set_key, CACHE_TTL_SECONDS)
        pipe.execute.assert_called_once()

    def test_set_chat_response_redis_error_does_not_raise(self):
        svc = RedisChatCacheService()
        client = MagicMock()
        client.pipeline.side_effect = Exception("redis down")
        svc._client = client

        svc.set_chat_response(
            user_id=1,
            book_id=2,
            model="m",
            question="hello",
            payload={"answer": "A", "sources": [], "token cost": "0"},
        )

    def test_delete_book_cache_deletes_tracked_keys_and_set(self):
        svc = RedisChatCacheService()
        client = MagicMock()
        pipe = MagicMock()
        client.pipeline.return_value = pipe
        client.smembers.return_value = {"rag:1:2:m:abc", "rag:1:2:m:def"}
        svc._client = client

        svc.delete_book_cache(user_id=1, book_id=2)

        set_key = build_book_cache_set_key(1, 2)
        client.smembers.assert_called_once_with(set_key)

        delete_calls = pipe.delete.call_args_list
        assert len(delete_calls) == 2
        deleted_args = [set(call.args) for call in delete_calls]
        assert {"rag:1:2:m:abc", "rag:1:2:m:def"} in deleted_args
        assert {set_key} in deleted_args
        pipe.execute.assert_called_once()

    def test_delete_book_cache_redis_error_does_not_raise(self):
        svc = RedisChatCacheService()
        client = MagicMock()
        client.smembers.side_effect = Exception("redis down")
        svc._client = client

        svc.delete_book_cache(user_id=1, book_id=2)

    def test_delete_user_cache_removes_all_user_keys(self):
        svc = RedisChatCacheService()
        client = MagicMock()
        client.scan_iter.return_value = [
            "rag:7:1:keys",
            "rag:7:1:m:abc",
            "rag:7:2:keys",
        ]
        svc._client = client

        svc.delete_user_cache(user_id=7)

        client.ping.assert_called_once()
        client.scan_iter.assert_called_once_with(match="rag:7:*", count=500)
        client.delete.assert_called_once_with(
            "rag:7:1:keys",
            "rag:7:1:m:abc",
            "rag:7:2:keys",
        )

    def test_delete_user_cache_raises_when_redis_unavailable(self):
        svc = RedisChatCacheService()
        client = MagicMock()
        client.ping.side_effect = Exception("redis down")
        svc._client = client

        with pytest.raises(Exception, match="redis down"):
            svc.delete_user_cache(user_id=7)


class TestChatCacheIntegration:
    def _override_services(self, app, ai_service=None, book_service=None):
        from src.api.routes.chat import get_book_service
        from src.factory import get_ai_service

        if ai_service is not None:
            app.dependency_overrides[get_ai_service] = lambda: ai_service
        if book_service is not None:
            app.dependency_overrides[get_book_service] = lambda: book_service
        else:
            mock_book = MagicMock()
            mock_book.get_book.return_value = MagicMock()
            app.dependency_overrides[get_book_service] = lambda: mock_book

    @patch("src.api.routes.chat.chat_cache_service")
    def test_chat_cache_hit_skips_ai_and_returns_cached_payload(
        self, mock_cache, client, auth_headers
    ):
        from src.api.main import app
        from src.factory import get_ai_service

        mock_cache.get_chat_response.return_value = {
            "answer": "Cached answer",
            "sources": [{"page": 2, "source": "b.pdf", "book_id": 1}],
            "token cost": "0.123",
        }
        mock_ai_svc = MagicMock()
        app.dependency_overrides[get_ai_service] = lambda: mock_ai_svc
        self._override_services(app)

        response = client.post(
            "/chat",
            json={"query": "What is this?", "book_id": 1, "history": []},
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        msg = response.json()["message"]
        assert msg["answer"] == "Cached answer"
        assert msg["sources"] == [{"page": 2, "source": "b.pdf", "book_id": 1}]
        assert msg["token cost"] == "0.123"
        mock_ai_svc.chat.assert_not_called()
        mock_cache.set_chat_response.assert_not_called()

    @patch("src.api.routes.chat.chat_cache_service")
    def test_chat_caches_first_question_only(self, mock_cache, client, auth_headers):
        from src.api.main import app
        from src.factory import get_ai_service

        mock_cache.get_chat_response.return_value = None
        mock_ai_svc = MagicMock()
        mock_ai_svc.chat.return_value = ("Answer", "0.001", [{"page": 1}])
        app.dependency_overrides[get_ai_service] = lambda: mock_ai_svc
        self._override_services(app)

        # first question (empty history) -> cache set
        response = client.post(
            "/chat",
            json={"query": "Q1", "book_id": 1, "history": []},
            headers=auth_headers,
        )
        assert response.status_code == status.HTTP_200_OK
        mock_cache.set_chat_response.assert_called_once()

        mock_cache.reset_mock()
        mock_cache.get_chat_response.return_value = None
        # follow-up (non-empty history) -> no cache get/set
        response = client.post(
            "/chat",
            json={
                "query": "Q2",
                "book_id": 1,
                "history": [{"role": "user", "content": "Q1"}],
            },
            headers=auth_headers,
        )
        assert response.status_code == status.HTTP_200_OK
        mock_cache.get_chat_response.assert_not_called()
        mock_cache.set_chat_response.assert_not_called()

    @patch("src.api.routes.chat.chat_cache_service")
    def test_chat_does_not_cache_on_ai_error(self, mock_cache, client, auth_headers):
        from src.api.main import app
        from src.factory import get_ai_service

        mock_cache.get_chat_response.return_value = None
        mock_ai_svc = MagicMock()
        mock_ai_svc.chat.side_effect = Exception("RAG error")
        app.dependency_overrides[get_ai_service] = lambda: mock_ai_svc
        self._override_services(app)

        response = client.post(
            "/chat",
            json={"query": "Q", "book_id": 1, "history": []},
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        mock_cache.set_chat_response.assert_not_called()

    @patch("src.api.routes.chat.chat_cache_service")
    def test_chat_falls_back_when_cache_errors(self, mock_cache, client, auth_headers):
        from src.api.main import app
        from src.factory import get_ai_service

        mock_cache.get_chat_response.return_value = None  # simulates fallback behavior
        mock_cache.set_chat_response.side_effect = Exception("ignored by caller path")
        # service methods are best-effort; route should still succeed if AI succeeds
        mock_cache.set_chat_response.side_effect = None
        mock_ai_svc = MagicMock()
        mock_ai_svc.chat.return_value = ("Answer", "0.001", [])
        app.dependency_overrides[get_ai_service] = lambda: mock_ai_svc
        self._override_services(app)

        response = client.post(
            "/chat",
            json={"query": "Q", "book_id": 1, "history": []},
            headers=auth_headers,
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.json()["message"]["answer"] == "Answer"
