from abc import ABC, abstractmethod

from src.core.oauth_provider import OAuthProvider
from src.models.auth import OAuthIdentity
from src.models.user import User


class AbstractAuthRepo(ABC):
    @abstractmethod
    def find_oauth_identity(
        self, provider: OAuthProvider, subject: str
    ) -> OAuthIdentity | None:
        raise NotImplementedError

    @abstractmethod
    def find_oauth_identity_for_user(
        self, user_id: int, provider: OAuthProvider
    ) -> OAuthIdentity | None:
        raise NotImplementedError

    @abstractmethod
    def find_oauth_identities_for_user(self, user_id: int) -> list[OAuthIdentity]:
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
    def create_oauth_user(
        self, name: str, email: str, subject: str, provider: OAuthProvider
    ) -> User:
        raise NotImplementedError

    @abstractmethod
    def create_oauth_identity(
        self, user_id: int, subject: str, provider: OAuthProvider
    ) -> None:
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
    def delete_user_account(self, user_id: int) -> None:
        raise NotImplementedError

    @abstractmethod
    def rollback(self) -> None:
        raise NotImplementedError
