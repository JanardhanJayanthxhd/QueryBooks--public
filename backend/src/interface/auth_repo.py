from abc import ABC, abstractmethod

from src.models.auth import OAuthIdentity
from src.models.user import User


class AbstractAuthRepo(ABC):
    @abstractmethod
    def find_oauth_identity(self, provider: str, subject: str) -> OAuthIdentity | None:
        raise NotImplementedError

    @abstractmethod
    def find_oauth_identity_for_user(
        self, user_id: int, provider: str
    ) -> OAuthIdentity | None:
        raise NotImplementedError

    @abstractmethod
    def find_user_by_id(self, user_id: int) -> User | None:
        raise NotImplementedError

    @abstractmethod
    def find_user_by_email(self, email: str) -> User | None:
        raise NotImplementedError

    @abstractmethod
    def user_name_exists(self, name: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def create_google_user(
        self, name: str, email: str, subject: str, provider: str
    ) -> User:
        raise NotImplementedError

    @abstractmethod
    def create_oauth_identity(self, user_id: int, subject: str, provider: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def create_user_session(
        self, user_id: int, token_hash: str, now: int, expires_at: int
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete_user_session(self, token_hash: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def rollback(self) -> None:
        raise NotImplementedError
