from abc import ABC, abstractmethod

from src.core.oauth_provider import OAuthProvider
from src.models.user import User


class AbstractAuthService(ABC):
    @abstractmethod
    def get_or_create_oauth_user(
        self, provider: OAuthProvider, subject: str, email: str, name: str
    ) -> User:
        raise NotImplementedError

    @abstractmethod
    def link_oauth_identity(
        self, provider: OAuthProvider, user_id: int, subject: str
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_linked_oauth_providers(self, user_id: int) -> list[OAuthProvider]:
        raise NotImplementedError

    @abstractmethod
    def create_user_session(self, user_id: int) -> tuple[str, int]:
        raise NotImplementedError

    @abstractmethod
    def revoke_user_session(self, session_token: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete_user_account(self, user_id: int) -> None:
        raise NotImplementedError
