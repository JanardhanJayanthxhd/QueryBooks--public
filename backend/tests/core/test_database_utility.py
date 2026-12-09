from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from src.core.utility import hash_password


class TestUserAuthentication:
    """Tests for user authentication functions"""

    def test_authenticate_user_success(self, test_db_session):
        """Test successful user authentication"""
        from src.models.user import User
        from src.repository.user_repo import UserRepository
        from src.schema.user import UserLogin

        # Create user
        user = User(
            name="Auth User",
            email="auth@test.com",
            password_hash=hash_password("correctpass"),
        )
        test_db_session.add(user)
        test_db_session.commit()

        # Authenticate
        repo = UserRepository(session=test_db_session)
        login = UserLogin(email="auth@test.com", password="correctpass")
        result = repo.authenticate_user(user=login)

        assert result is not None
        assert result.email == "auth@test.com"

    def test_authenticate_user_wrong_password(self, test_db_session):
        """Test authentication with wrong password"""
        from src.models.user import User
        from src.repository.user_repo import UserRepository
        from src.schema.user import UserLogin

        user = User(
            name="Auth User",
            email="auth@test.com",
            password_hash=hash_password("correctpass"),
        )
        test_db_session.add(user)
        test_db_session.commit()

        repo = UserRepository(session=test_db_session)
        login = UserLogin(email="auth@test.com", password="wrongpass")

        with pytest.raises(HTTPException) as exc_info:
            repo.authenticate_user(user=login)

        assert exc_info.value.status_code == 401
        assert "Invalid email or password" in exc_info.value.detail

    def test_authenticate_user_not_found(self, test_db_session):
        """Test authentication with non-existent user"""
        from src.repository.user_repo import UserRepository
        from src.schema.user import UserLogin

        repo = UserRepository(session=test_db_session)
        login = UserLogin(email="notfound@test.com", password="pass")

        with pytest.raises(HTTPException) as exc_info:
            repo.authenticate_user(user=login)

        assert exc_info.value.status_code == 401
        assert "Unable to find user" in exc_info.value.detail


class TestUserManagement:
    """Tests for user management functions"""

    def test_fetch_user_by_email_found(self, test_db_session, test_user):
        """Test fetching existing user by email"""
        from src.repository.user_repo import UserRepository

        repo = UserRepository(session=test_db_session)
        user = repo.fetch_existing_user_by_email(email=test_user.email)

        assert user is not None
        assert user.email == test_user.email
        assert user.id == test_user.id

    def test_fetch_user_by_email_not_found(self, test_db_session):
        """Test fetching non-existent user returns None"""
        from src.repository.user_repo import UserRepository

        repo = UserRepository(session=test_db_session)
        user = repo.fetch_existing_user_by_email(email="nonexistent@test.com")

        assert user is None

    def test_check_existing_user_exists(self, test_db_session, test_user):
        """Test checking if user exists returns a user object"""
        from src.repository.user_repo import UserRepository

        repo = UserRepository(session=test_db_session)
        existing = repo.fetch_existing_user_by_email(email=test_user.email)

        assert existing is not None

    def test_check_existing_user_not_exists(self, test_db_session):
        """Test checking non-existent user returns None"""
        from src.repository.user_repo import UserRepository

        repo = UserRepository(session=test_db_session)
        existing = repo.fetch_existing_user_by_email(email="new@test.com")

        assert existing is None

    def test_add_commit_refresh_db(self, test_db_session):
        """Test database add/commit/refresh helper"""
        from src.models.user import User
        from src.repository.utility import add_commit_refresh_db

        new_user = User(
            name="New User",
            email="newuser@test.com",
            password_hash=hash_password("pass123"),
        )

        add_commit_refresh_db(object=new_user, db=test_db_session)

        # User should have ID after commit
        assert new_user.id is not None

        # Should be retrievable from DB
        retrieved = (
            test_db_session.query(User).filter_by(email="newuser@test.com").first()
        )
        assert retrieved is not None


class TestBookEmbeddingCounts:
    """Tests for book embedding counts."""

    @patch("src.repository.data_repo.psycopg.connect")
    def test_count_book_embeddings(self, mock_connect):
        from src.repository.data_repo import DataRepository

        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = (42,)

        mock_conn = MagicMock()
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=None)

        mock_connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
        mock_connect.return_value.__exit__ = MagicMock(return_value=None)

        repo = DataRepository()
        assert repo.count_book_embeddings(book_id=7, user_id=1) == 42

    @patch("src.repository.data_repo.psycopg.connect")
    def test_count_books_embeddings(self, mock_connect):
        from src.repository.data_repo import DataRepository

        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [(7, 32), (9, 64)]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value.__enter__ = MagicMock(return_value=mock_cursor)
        mock_conn.cursor.return_value.__exit__ = MagicMock(return_value=None)

        mock_connect.return_value.__enter__ = MagicMock(return_value=mock_conn)
        mock_connect.return_value.__exit__ = MagicMock(return_value=None)

        repo = DataRepository()
        assert repo.count_books_embeddings(book_ids=[7, 9], user_id=1) == {
            7: 32,
            9: 64,
        }
