import time

import pytest
from fastapi import HTTPException


def _session_cookie(client, db, user):
    from src.core.session_utility import SESSION_COOKIE_NAME
    from src.core.utility import hash_str
    from src.models.auth import UserSession

    raw_token = "test-session-token"
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_str(raw_token),
            expires_at=int(time.time()) + 600,
        )
    )
    db.commit()
    client.cookies.set(SESSION_COOKIE_NAME, raw_token)
    return raw_token


def test_cookie_session_authenticates_current_user(client, test_db_session, test_user):
    _session_cookie(client, test_db_session, test_user)

    response = client.get("/user/me")

    assert response.status_code == 200
    assert response.json()["message"]["email"] == test_user.email


@pytest.mark.parametrize("delete_path", ["/auth/account", "/user/account"])
def test_delete_account_cleans_user_data_and_external_stores(
    client, test_db_session, test_user, delete_path
):
    from unittest.mock import MagicMock

    from src.api.main import app
    from src.api.routes.auth import (
        get_account_cache_service,
        get_account_data_service,
    )
    from src.core.constants import settings
    from src.models.auth import OAuthIdentity, UserSession
    from src.models.book import Book, BookUploadStatus
    from src.models.user import User

    user_id = test_user.id
    _session_cookie(client, test_db_session, test_user)
    test_db_session.add(
        Book(
            user_id=user_id,
            title="Book",
            original_filename="book.pdf",
            file_hash="book-hash",
            status=BookUploadStatus.READY,
        )
    )
    test_db_session.add(
        OAuthIdentity(
            user_id=user_id,
            provider="google",
            provider_subject="google-account-id",
        )
    )
    test_db_session.commit()
    data_service = MagicMock()
    cache_service = MagicMock()
    app.dependency_overrides[get_account_data_service] = lambda: data_service
    app.dependency_overrides[get_account_cache_service] = lambda: cache_service

    response = client.delete(
        delete_path, headers={"Origin": settings.FE_URL.rstrip("/")}
    )

    assert response.status_code == 204
    data_service.delete_user_embeddings.assert_called_once_with(user_id=user_id)
    cache_service.delete_user_cache.assert_called_once_with(user_id=user_id)
    assert test_db_session.query(User).filter_by(id=user_id).count() == 0
    assert test_db_session.query(Book).filter_by(user_id=user_id).count() == 0
    assert test_db_session.query(OAuthIdentity).filter_by(user_id=user_id).count() == 0
    assert test_db_session.query(UserSession).filter_by(user_id=user_id).count() == 0


def test_delete_account_rejects_untrusted_origin(client, test_db_session, test_user):
    from unittest.mock import MagicMock

    from src.api.main import app
    from src.api.routes.auth import (
        get_account_cache_service,
        get_account_data_service,
    )
    from src.models.user import User

    _session_cookie(client, test_db_session, test_user)
    data_service = MagicMock()
    cache_service = MagicMock()
    app.dependency_overrides[get_account_data_service] = lambda: data_service
    app.dependency_overrides[get_account_cache_service] = lambda: cache_service

    response = client.delete(
        "/auth/account",
        headers={"Origin": "https://attacker.example"},
    )

    assert response.status_code == 403
    data_service.delete_user_embeddings.assert_not_called()
    cache_service.delete_user_cache.assert_not_called()
    assert test_db_session.query(User).filter_by(id=test_user.id).count() == 1


def test_delete_account_does_not_remove_user_if_external_cleanup_fails(
    client, test_db_session, test_user
):
    from unittest.mock import MagicMock

    import psycopg

    from src.api.main import app
    from src.api.routes.auth import (
        get_account_cache_service,
        get_account_data_service,
    )
    from src.core.constants import settings
    from src.models.user import User

    _session_cookie(client, test_db_session, test_user)
    data_service = MagicMock()
    data_service.delete_user_embeddings.side_effect = psycopg.OperationalError(
        "vector store unavailable"
    )
    cache_service = MagicMock()
    app.dependency_overrides[get_account_data_service] = lambda: data_service
    app.dependency_overrides[get_account_cache_service] = lambda: cache_service

    response = client.delete(
        "/auth/account",
        headers={"Origin": settings.FE_URL.rstrip("/")},
    )

    assert response.status_code == 503
    data_service.delete_user_embeddings.assert_called_once_with(user_id=test_user.id)
    cache_service.delete_user_cache.assert_called_once_with(user_id=test_user.id)
    assert test_db_session.query(User).filter_by(id=test_user.id).count() == 1


def test_auth_identities_reports_linked_provider(client, test_db_session, test_user):
    from src.models.auth import OAuthIdentity

    _session_cookie(client, test_db_session, test_user)
    test_db_session.add(
        OAuthIdentity(
            user_id=test_user.id,
            provider="google",
            provider_subject="google-account-id",
        )
    )
    test_db_session.commit()

    response = client.get("/auth/identities")

    assert response.status_code == 200
    assert response.json() == {"linked_providers": ["google"]}


def test_auth_identities_reports_oauth_only_user(client, test_db_session):
    from src.models.auth import OAuthIdentity
    from src.models.user import User

    user = User(
        name="OAuth-only user",
        email="oauth-only@example.com",
        password_hash=None,
    )
    test_db_session.add(user)
    test_db_session.commit()
    test_db_session.refresh(user)
    _session_cookie(client, test_db_session, user)
    test_db_session.add(
        OAuthIdentity(
            user_id=user.id,
            provider="github",
            provider_subject="github-account-id",
        )
    )
    test_db_session.commit()

    response = client.get("/auth/identities")

    assert response.status_code == 200
    assert response.json() == {"linked_providers": ["github"]}


def test_expired_cookie_session_is_rejected(client, test_db_session, test_user):
    from src.core.session_utility import SESSION_COOKIE_NAME
    from src.core.utility import hash_str
    from src.models.auth import UserSession

    raw_token = "expired-test-session"
    test_db_session.add(
        UserSession(
            user_id=test_user.id,
            token_hash=hash_str(raw_token),
            expires_at=int(time.time()) - 1,
        )
    )
    test_db_session.commit()
    client.cookies.set(SESSION_COOKIE_NAME, raw_token)

    response = client.get("/user/me")

    assert response.status_code == 401


def test_cookie_authenticated_mutation_requires_frontend_origin(
    client, test_db_session, test_user
):
    _session_cookie(client, test_db_session, test_user)

    response = client.post(
        "/chat",
        json={"query": "hello", "book_id": 1, "history": []},
        headers={"Origin": "https://attacker.example"},
    )

    assert response.status_code == 403


def test_bearer_token_takes_precedence_over_cookie_session(
    client, test_db_session, test_user
):
    from src.core.jwt import create_access_token
    from src.models.user import User

    cookie_user = test_user
    bearer_user = User(
        name="Bearer User",
        email="bearer@example.com",
        password_hash="unused",
    )
    test_db_session.add(bearer_user)
    test_db_session.commit()
    test_db_session.refresh(bearer_user)
    _session_cookie(client, test_db_session, cookie_user)
    bearer = create_access_token(
        {"email": bearer_user.email, "id": bearer_user.id},
        expires_delta=None,
    )

    response = client.get("/user/me", headers={"Authorization": f"Bearer {bearer}"})

    assert response.status_code == 200
    assert response.json()["message"]["email"] == bearer_user.email


def test_logout_revokes_the_cookie_session(client, test_db_session, test_user):
    from src.core.constants import settings
    from src.core.session_utility import SESSION_COOKIE_NAME

    _session_cookie(client, test_db_session, test_user)

    response = client.post(
        "/auth/logout",
        headers={"Origin": settings.FE_URL.rstrip("/")},
    )

    assert response.status_code == 204
    assert "Max-Age=0" in response.headers["set-cookie"]
    assert SESSION_COOKIE_NAME in response.headers["set-cookie"]
    assert client.get("/user/me").status_code == 401


def test_new_session_creation_preserves_other_active_sessions(
    test_db_session, test_user
):
    from src.core.utility import hash_str
    from src.models.auth import UserSession
    from src.repository.auth_repo import AuthRepository
    from src.services.auth_service import AuthService

    active_session = UserSession(
        user_id=test_user.id,
        token_hash=hash_str("existing-active-session"),
        expires_at=int(time.time()) + 3600,
    )
    test_db_session.add(active_session)
    test_db_session.commit()
    service = AuthService(repo=AuthRepository(session=test_db_session))

    token, lifetime = service.create_user_session(test_user.id)

    assert token
    assert lifetime > 0
    assert (
        test_db_session.query(UserSession)
        .filter(UserSession.token_hash == hash_str("existing-active-session"))
        .first()
        is not None
    )


def test_google_claim_validation_requires_verified_email():
    from src.core.oauth_utility import validate_google_claims

    with pytest.raises(HTTPException) as error:
        validate_google_claims(
            {
                "userinfo": {
                    "sub": "google-subject",
                    "email": "user@example.com",
                    "email_verified": False,
                }
            }
        )

    assert error.value.status_code == 401


def test_new_google_identity_creates_passwordless_user(test_db_session):
    from src.core.oauth_provider import OAuthProvider
    from src.repository.auth_repo import AuthRepository
    from src.services.auth_service import AuthService
    from src.models.auth import OAuthIdentity

    service = AuthService(repo=AuthRepository(session=test_db_session))
    user = service.get_or_create_oauth_user(
        provider=OAuthProvider.GOOGLE,
        subject="google-subject-123",
        email="new-user@example.com",
        name="New User",
    )

    assert user.email == "new-user@example.com"
    assert user.password_hash is None
    identity = test_db_session.query(OAuthIdentity).one()
    assert identity.user_id == user.id
    assert identity.provider == "google"
    assert identity.provider_subject == "google-subject-123"


def test_google_sign_in_does_not_automatically_link_matching_email(
    test_db_session, test_user
):
    from src.core.oauth_provider import OAuthProvider
    from src.repository.auth_repo import AuthRepository
    from src.services.auth_service import AuthService

    service = AuthService(repo=AuthRepository(session=test_db_session))
    with pytest.raises(HTTPException) as error:
        service.get_or_create_oauth_user(
            provider=OAuthProvider.GOOGLE,
            subject="another-google-subject",
            email=test_user.email,
            name=test_user.name,
        )

    assert error.value.status_code == 409


def test_explicit_link_associates_google_identity_with_existing_user(
    test_db_session, test_user
):
    from src.core.oauth_provider import OAuthProvider
    from src.repository.auth_repo import AuthRepository
    from src.services.auth_service import AuthService

    service = AuthService(repo=AuthRepository(session=test_db_session))
    service.link_oauth_identity(
        OAuthProvider.GOOGLE, test_user.id, "existing-google-subject"
    )

    linked_user = service.get_or_create_oauth_user(
        provider=OAuthProvider.GOOGLE,
        subject="existing-google-subject",
        email="a-different-google-email@example.com",
        name="Different Name",
    )

    assert linked_user.id == test_user.id


def test_google_identity_cannot_be_linked_to_two_users(test_db_session, test_user):
    from fastapi import HTTPException

    from src.core.oauth_provider import OAuthProvider
    from src.models.user import User
    from src.repository.auth_repo import AuthRepository
    from src.services.auth_service import AuthService

    service = AuthService(repo=AuthRepository(session=test_db_session))
    other_user = User(
        name="Another User",
        email="another-user@example.com",
        password_hash="unused",
    )
    test_db_session.add(other_user)
    test_db_session.commit()
    test_db_session.refresh(other_user)
    service.link_oauth_identity(
        OAuthProvider.GOOGLE, test_user.id, "owned-google-subject"
    )

    with pytest.raises(HTTPException) as error:
        service.link_oauth_identity(
            OAuthProvider.GOOGLE, other_user.id, "owned-google-subject"
        )

    assert error.value.status_code == 409


def test_new_github_identity_uses_provider_subject(test_db_session):
    from src.core.oauth_provider import OAuthProvider
    from src.repository.auth_repo import AuthRepository
    from src.services.auth_service import AuthService
    from src.models.auth import OAuthIdentity

    service = AuthService(repo=AuthRepository(session=test_db_session))
    user = service.get_or_create_oauth_user(
        provider=OAuthProvider.GITHUB,
        subject="123456",
        email="github-user@example.com",
        name="GitHub User",
    )

    identity = test_db_session.query(OAuthIdentity).one()
    assert user.email == "github-user@example.com"
    assert identity.provider == "github"
    assert identity.provider_subject == "123456"
