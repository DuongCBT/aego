import uuid
from abc import ABC, abstractmethod
from typing import TypedDict


class StoredRefreshToken(TypedDict):
    user_id: str
    workspace_id: str
    issued_at: str
    rotated_from: str


class RefreshTokenStore(ABC):
    """Allowlist port for refresh tokens (docs/06-api/02-authentication.md:
    refresh tokens are stored, revocable, and rotated on every use). A refresh
    token whose jti is absent here is invalid even with a valid signature."""

    @abstractmethod
    async def save(
        self,
        jti: str,
        *,
        user_id: uuid.UUID,
        workspace_id: uuid.UUID,
        ttl_seconds: int,
        rotated_from: str | None = None,
    ) -> None: ...

    @abstractmethod
    async def get(self, jti: str) -> StoredRefreshToken | None: ...

    @abstractmethod
    async def revoke(self, jti: str) -> None: ...

    @abstractmethod
    async def revoke_all_for_user(self, user_id: uuid.UUID) -> None: ...
