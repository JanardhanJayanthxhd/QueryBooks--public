import json
import re
from hashlib import sha256
from typing import Any

import redis

from src.core.constants import settings
from src.core.log import get_logger

logger = get_logger(__name__)

CACHE_TTL_SECONDS = 86400  # 1 day


def normalize_question(question: str) -> str:
    """Normalize question text for stable cache key hashing."""
    return re.sub(r"\s+", " ", question.strip().lower())


def build_chat_cache_key(user_id: int, book_id: int, model: str, question: str) -> str:
    """Build Redis key for a per-book, per-model chat question."""
    normalized = normalize_question(question)
    question_hash = sha256(normalized.encode("utf-8")).hexdigest()
    return f"rag:{user_id}:{book_id}:{model}:{question_hash}"


def build_book_cache_set_key(user_id: int, book_id: int) -> str:
    """Redis set key tracking all cache keys for a user's book."""
    return f"rag:{user_id}:{book_id}:keys"


class RedisChatCacheService:
    """Redis-backed cache for per-book chat responses.

    All operations are best-effort: Redis failures are logged and treated as
    cache misses/no-ops so chat and book operations never fail due to cache.
    """

    def __init__(self) -> None:
        self._client: redis.Redis | None = None

    def _get_client(self) -> redis.Redis | None:
        if self._client is not None:
            return self._client
        try:
            self._client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                password=settings.REDIS_PASSWORD or None,
                decode_responses=True,
                socket_connect_timeout=0.5,
                socket_timeout=0.5,
            )
        except Exception:
            logger.exception("Failed to initialize Redis cache client")
            self._client = None
        return self._client

    def get_chat_response(
        self, *, user_id: int, book_id: int, model: str, question: str
    ) -> dict[str, Any] | None:
        """Return cached full chat payload for a first-question cache hit, else None."""
        try:
            client = self._get_client()
            if client is None:
                return None
            key = build_chat_cache_key(user_id, book_id, model, question)
            cached = client.get(key)
            if not cached:
                return None
            payload = json.loads(cached)
            if not isinstance(payload, dict):
                return None
            logger.info("Chat cache hit for user_id=%s book_id=%s", user_id, book_id)
            return payload
        except Exception:
            logger.exception(
                "Redis cache get failed for user_id=%s book_id=%s", user_id, book_id
            )
            return None

    def set_chat_response(
        self,
        *,
        user_id: int,
        book_id: int,
        model: str,
        question: str,
        payload: dict[str, Any],
    ) -> None:
        """Cache full chat payload with TTL and track key for book-level deletion."""
        try:
            client = self._get_client()
            if client is None:
                return
            key = build_chat_cache_key(user_id, book_id, model, question)
            set_key = build_book_cache_set_key(user_id, book_id)
            value = json.dumps(payload)
            pipe = client.pipeline()
            pipe.set(key, value, ex=CACHE_TTL_SECONDS)
            pipe.sadd(set_key, key)
            pipe.expire(set_key, CACHE_TTL_SECONDS)
            pipe.execute()
        except Exception:
            logger.exception(
                "Redis cache set failed for user_id=%s book_id=%s", user_id, book_id
            )

    def delete_book_cache(self, *, user_id: int, book_id: int) -> None:
        """Delete all tracked cache keys for a user's book (best-effort)."""
        try:
            client = self._get_client()
            if client is None:
                return
            set_key = build_book_cache_set_key(user_id, book_id)
            keys = list(client.smembers(set_key) or [])
            pipe = client.pipeline()
            if keys:
                pipe.delete(*keys)
            pipe.delete(set_key)
            pipe.execute()
        except Exception:
            logger.exception(
                "Redis cache delete failed for user_id=%s book_id=%s", user_id, book_id
            )

    def delete_user_cache(self, *, user_id: int) -> None:
        """Delete all Redis keys owned by a user, raising if cleanup fails."""
        client = self._get_client()
        if client is None:
            raise ConnectionError("Redis cache client is unavailable")

        try:
            client.ping()
            keys = list(client.scan_iter(match=f"rag:{user_id}:*", count=500))
            for start in range(0, len(keys), 500):
                client.delete(*keys[start : start + 500])
        except Exception:
            logger.exception("Redis cache delete failed for user_id=%s", user_id)
            raise
