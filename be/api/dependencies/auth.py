import uuid
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.database import get_session
from config.settings import Settings, get_settings
from domain.entities.audit_log import AuditLog
from domain.entities.user import User
from domain.value_objects.audit import AuditStatus
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_user_repository import PostgresUserRepository
from infrastructure.security.jwt_handler import TokenError, decode_token

_bearer_scheme = HTTPBearer(auto_error=True)


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer_scheme)],
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User:
    # JWTAuthenticationMiddleware already validated the token for /api/v1
    # routes and stashed the payload; decode again only if absent (e.g. the
    # dependency is used outside the middleware's scope).
    payload: dict[str, Any] | None = getattr(request.state, "token_payload", None)
    if payload is None:
        try:
            payload = decode_token(credentials.credentials, settings)
        except TokenError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token"
            ) from exc
        if payload.get("type") != "access":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type"
            )

    user_repository = PostgresUserRepository(session)
    user = await user_repository.get_by_id(uuid.UUID(payload["sub"]))
    if user is None or not user.is_active():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive"
        )

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_permission(permission: str) -> Callable[..., User]:
    """RBAC guard — every protected route declares the single permission it
    requires (docs/06-api: 'every endpoint must declare its required
    permission; authorization logic lives in application layer').

    Denials are audited per docs/07-security/02-rbac.md §22 ('Permission
    denied' is a required audit event). Grants are not — logging every
    successful read would flood the audit log; sensitive successful actions
    are already audited individually by their own service methods."""

    async def _check(
        user: CurrentUser, session: Annotated[AsyncSession, Depends(get_session)]
    ) -> User:
        if not user.has_permission(permission):
            audit_logs = PostgresAuditLogRepository(session)
            await audit_logs.add(
                AuditLog.record(
                    user.id,
                    "Permission",
                    None,
                    "PERMISSION_DENIED",
                    {"permission": permission, "workspaceId": str(user.workspace_id)},
                    status=AuditStatus.DENIED,
                )
            )
            await session.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {permission}",
            )
        return user

    return _check
