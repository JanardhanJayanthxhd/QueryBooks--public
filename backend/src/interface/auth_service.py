from abc import ABC, abstractmethod

from src.models.user import User


class AbstractAuthService(ABC):
    @abstractmethod
    def get_or_create_google_user(self, subject: str, email: str, name: str) -> User:
        raise NotImplementedError

    @abstractmethod
    def link_google_identity(self, user_id: int, subject: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def create_user_session(self, user_id: int) -> tuple[str, int]:
        raise NotImplementedError

    @abstractmethod
    def revoke_user_session(self, session_token: str) -> None:
        raise NotImplementedError
