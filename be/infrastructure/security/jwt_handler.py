import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt

from config.settings import Settings


class TokenError(Exception):
    pass


def create_access_token(
    *,
    user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    username: str,
    roles: list[str],
    settings: Settings,
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "workspaceId": str(workspace_id),
        "username": username,
        "roles": roles,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        "type": "access",
        # Session ID (docs/07-security/03-audit-log.md §7/§14): one jti per
        # issued access token, surfaced into every audit record created
        # while that token is presented (see infrastructure/observability/
        # request_context.py). Distinct from the refresh token's own jti,
        # which identifies the RefreshTokenStore allowlist entry instead.
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(*, user_id: uuid.UUID, jti: str, settings: Settings) -> str:
    """jti identifies this token in the RefreshTokenStore allowlist so it can
    be rotated and revoked individually."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "jti": jti,
        "iat": now,
        "exp": now + timedelta(days=settings.refresh_token_expire_days),
        "type": "refresh",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str, settings: Settings) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise TokenError(str(exc)) from exc
