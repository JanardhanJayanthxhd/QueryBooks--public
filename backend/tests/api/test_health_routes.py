from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import redis
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError


def test_health_returns_ok_when_dependencies_are_available(client, monkeypatch):
    monkeypatch.setattr("src.core.health.check_redis", lambda: None)
    monkeypatch.setattr("src.core.health.check_llm_provider", lambda: None)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "checks": {"database": "ok", "redis": "ok", "openai": "ok"},
    }


def test_health_returns_503_when_database_is_unavailable(
    client, test_db_session, monkeypatch
):
    monkeypatch.setattr("src.core.health.check_redis", lambda: None)
    monkeypatch.setattr("src.core.health.check_llm_provider", lambda: None)
    with patch.object(
        test_db_session,
        "execute",
        side_effect=SQLAlchemyError("Database unavailable"),
    ):
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {
        "status": "unhealthy",
        "checks": {"database": "unavailable", "redis": "ok", "openai": "ok"},
    }


def test_health_is_degraded_when_optional_redis_is_unavailable(client, monkeypatch):
    def fail_redis_check():
        raise redis.RedisError("Redis unavailable")

    monkeypatch.setattr("src.core.health.check_redis", fail_redis_check)
    monkeypatch.setattr("src.core.health.check_llm_provider", lambda: None)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "checks": {"database": "ok", "redis": "unavailable", "openai": "ok"},
    }


def test_ollama_health_check_uses_configured_api(monkeypatch):
    from src.core.health import check_llm_provider

    monkeypatch.setattr("src.core.health.settings.LLM_PROVIDER", "ollama")
    monkeypatch.setattr(
        "src.core.health.settings.OLLAMA_BASE_URL", "http://ollama:11434/"
    )
    mock_response = MagicMock()

    with patch("src.core.health.httpx.Client") as client_class:
        client_class.return_value.__enter__.return_value.get.return_value = (
            mock_response
        )

        check_llm_provider()

    client_class.return_value.__enter__.return_value.get.assert_called_once_with(
        "http://ollama:11434/api/tags", headers=None
    )
    mock_response.raise_for_status.assert_called_once_with()


def test_startup_fails_when_database_is_unavailable():
    from src.api.main import app

    with (
        patch(
            "src.core.config.engine.connect",
            side_effect=SQLAlchemyError("Database unavailable"),
        ),
        patch("src.core.health.check_redis"),
        patch("src.core.health.check_llm_provider"),
        pytest.raises(SQLAlchemyError, match="Database unavailable"),
    ):
        with TestClient(app):
            pass


def test_startup_runs_all_health_checks_and_warns_if_redis_is_down():
    from src.api.main import app

    with (
        patch("src.core.config.engine", autospec=True) as mock_engine,
        patch(
            "src.core.health.check_redis",
            side_effect=redis.RedisError("Redis unavailable"),
        ),
        patch("src.core.health.check_llm_provider") as mock_llm_check,
        patch("src.core.config.Base.metadata.create_all") as mock_create_all,
        patch("src.core.config.procrastinate_app.open", MagicMock()),
        patch(
            "src.core.config.procrastinate_app.open_async",
            MagicMock(return_value=AsyncMock()),
        ),
    ):
        connection = MagicMock()
        mock_engine.connect.return_value.__enter__.return_value = connection

        with TestClient(app):
            pass

    connection.execute.assert_called_once()
    mock_llm_check.assert_called_once()
    mock_create_all.assert_called_once_with(bind=mock_engine)
