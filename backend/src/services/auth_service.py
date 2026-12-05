import secrets
import time

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError

from src.core.constants import settings
from src.core.oauth_provider import OAuthProvider
from src.core.utility import hash_str
from src.interface.auth_repo import AbstractAuthRepo
from src.interface.auth_service import AbstractAuthService
from src.models.user import User


class AuthService(AbstractAuthService):
    def __init__(self, repo: AbstractAuthRepo) -> None:
        self.repo = repo

    def get_or_create_oauth_user(
        self, provider: OAuthProvider, subject: str, email: str, name: str
    ) -> User:
        identity = self.repo.find_oauth_identity(provider, subject)
        if identity:
            user = self.repo.find_user_by_id(identity.user_id)
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="The linked QueryBooks account no longer exists",
                )
            return user

        if self.repo.find_user_by_email(email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "A QueryBooks account already uses this email. Sign in to "
                    f"that account and explicitly link {provider.value.title()} "
                    f"before using {provider.value.title()} sign-in."
                ),
            )

        user_name = self._unique_user_name(name, email, provider)
        try:
            return self.repo.create_oauth_user(
                name=user_name,
                email=email,
                subject=subject,
                provider=provider,
            )
        except IntegrityError as error:
            self.repo.rollback()
            identity = self.repo.find_oauth_identity(provider, subject)
            if identity:
                user = self.repo.find_user_by_id(identity.user_id)
                if user:
                    return user
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "The account could not be created; please retry "
                    f"{provider.value.title()} sign-in."
                ),
            ) from error

    def link_oauth_identity(
        self, provider: OAuthProvider, user_id: int, subject: str
    ) -> None:
        if not self.repo.find_user_by_id(user_id):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="The QueryBooks account for this linking request no longer exists",
            )

        identity = self.repo.find_oauth_identity(provider, subject)
        if identity:
            if identity.user_id != user_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"This {provider.value.title()} account is already linked to another user",
                )
            return

        if self.repo.find_oauth_identity_for_user(user_id, provider):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A {provider.value.title()} account is already linked to this QueryBooks account",
            )

        try:
            self.repo.create_oauth_identity(
                user_id=user_id,
                subject=subject,
                provider=provider,
            )
        except IntegrityError as error:
            self.repo.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"This {provider.value.title()} account could not be linked",
            ) from error

    def get_linked_oauth_providers(self, user_id: int) -> list[OAuthProvider]:
        identities = self.repo.find_oauth_identities_for_user(user_id)
        return [OAuthProvider(identity.provider) for identity in identities]

    def create_user_session(self, user_id: int) -> tuple[str, int]:
        token = secrets.token_urlsafe(32)
        now = int(time.time())
        lifetime = settings.SESSION_LIFETIME_SECONDS
        self.repo.create_user_session(
            user_id=user_id,
            token_hash=hash_str(token),
            now=now,
            expires_at=now + lifetime,
        )
        return token, lifetime

    def revoke_user_session(self, session_token: str) -> None:
        self.repo.delete_user_session(token_hash=hash_str(session_token))

    def delete_user_account(self, user_id: int) -> None:
        if not self.repo.find_user_by_id(user_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="QueryBooks account not found",
            )
        self.repo.delete_user_account(user_id)

    def _unique_user_name(
        self,
        preferred_name: str,
        email: str,
        provider: OAuthProvider = OAuthProvider.GOOGLE,
    ) -> str:
        fallback = f"{provider.value.title()} user"
        base = (preferred_name.strip() or email.partition("@")[0] or fallback)[:150]
        if not self.repo.user_name_exists(base):
            return base

        while True:
            suffix = f"-{secrets.token_hex(4)}"
            candidate = f"{base[: 150 - len(suffix)]}{suffix}"
            if not self.repo.user_name_exists(candidate):
                return candidate
