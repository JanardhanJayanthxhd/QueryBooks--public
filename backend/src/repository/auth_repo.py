from sqlalchemy import func
from sqlalchemy.orm import Session

from src.core.oauth_provider import OAuthProvider
from src.interface.auth_repo import AbstractAuthRepo
from src.models.auth import OAuthIdentity, UserSession
from src.models.book import Book
from src.models.user import User


class AuthRepository(AbstractAuthRepo):
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_oauth_identity(
        self, provider: OAuthProvider, subject: str
    ) -> OAuthIdentity | None:
        return (
            self.session.query(OAuthIdentity)
            .filter_by(provider=provider.value, provider_subject=subject)
            .first()
        )

    def find_oauth_identity_for_user(
        self, user_id: int, provider: OAuthProvider
    ) -> OAuthIdentity | None:
        return (
            self.session.query(OAuthIdentity)
            .filter_by(user_id=user_id, provider=provider.value)
            .first()
        )

    def find_oauth_identities_for_user(self, user_id: int) -> list[OAuthIdentity]:
        return self.session.query(OAuthIdentity).filter_by(user_id=user_id).all()

    def find_user_by_id(self, user_id: int) -> User | None:
        return self.session.query(User).filter_by(id=user_id).first()

    def find_user_by_email(self, email: str) -> User | None:
        return (
            self.session.query(User)
            .filter(func.lower(User.email) == email.lower())
            .first()
        )

    def user_name_exists(self, name: str) -> bool:
        return self.session.query(User.id).filter_by(name=name).first() is not None

    def create_oauth_user(
        self, name: str, email: str, subject: str, provider: OAuthProvider
    ) -> User:
        user = User(name=name, email=email, password_hash=None)
        self.session.add(user)
        self.session.flush()
        self.session.add(
            OAuthIdentity(
                user_id=user.id,
                provider=provider.value,
                provider_subject=subject,
            )
        )
        self.session.commit()
        self.session.refresh(user)
        return user

    def create_oauth_identity(
        self, user_id: int, subject: str, provider: OAuthProvider
    ) -> None:
        self.session.add(
            OAuthIdentity(
                user_id=user_id,
                provider=provider.value,
                provider_subject=subject,
            )
        )
        self.session.commit()

    def create_user_session(
        self, user_id: int, token_hash: str, now: int, expires_at: int
    ) -> None:
        self.session.query(UserSession).filter(UserSession.expires_at <= now).delete(
            synchronize_session=False
        )
        self.session.add(
            UserSession(
                user_id=user_id,
                token_hash=token_hash,
                expires_at=expires_at,
            )
        )
        self.session.commit()

    def delete_user_session(self, token_hash: str) -> None:
        self.session.query(UserSession).filter_by(token_hash=token_hash).delete(
            synchronize_session=False
        )
        self.session.commit()

    def delete_user_account(self, user_id: int) -> None:
        self.session.query(Book).filter_by(user_id=user_id).delete(
            synchronize_session=False
        )
        self.session.query(OAuthIdentity).filter_by(user_id=user_id).delete(
            synchronize_session=False
        )
        self.session.query(UserSession).filter_by(user_id=user_id).delete(
            synchronize_session=False
        )
        self.session.query(User).filter_by(id=user_id).delete(synchronize_session=False)
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()
