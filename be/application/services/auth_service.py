import uuid

from config.settings import Settings
from domain.entities.audit_log import AuditLog
from domain.entities.user import User
from domain.exceptions.errors import AccountLockedError, InvalidCredentialsError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.login_attempt_tracker import LoginAttemptTracker
from domain.repositories.refresh_token_store import RefreshTokenStore
from domain.repositories.user_repository import UserRepository
from domain.value_objects.audit import AuditStatus
from infrastructure.security.jwt_handler import (
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from infrastructure.security.password_hasher import verify_password


class AuthService:
    """Login / refresh / logout orchestration.

    Refresh tokens are allowlisted in the RefreshTokenStore and rotated on
    every use; presenting a signature-valid token whose jti is no longer
    stored is treated as reuse of a rotated/revoked token and revokes every
    session of that user (docs/06-api/02-authentication.md, 07-security)."""

    def __init__(
        self,
        user_repository: UserRepository,
        audit_log_repository: AuditLogRepository,
        refresh_token_store: RefreshTokenStore,
        login_attempt_tracker: LoginAttemptTracker,
        settings: Settings,
    ) -> None:
        self._users = user_repository
        self._audit_logs = audit_log_repository
        self._refresh_tokens = refresh_token_store
        self._login_attempts = login_attempt_tracker
        self._settings = settings

    async def login(self, email: str, password: str) -> tuple[User, str, str, int]:
        if await self._login_attempts.is_locked(email):
            await self._audit_logs.add(
                AuditLog.record(
                    None, "User", None, "LOGIN_BLOCKED_LOCKED", {"email": email},
                    status=AuditStatus.DENIED,
                )
            )
            raise AccountLockedError()

        user = await self._users.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            await self._record_failed_login(email)
            raise InvalidCredentialsError()
        if not user.is_active():
            await self._record_failed_login(email)
            raise InvalidCredentialsError("User account is disabled")

        await self._login_attempts.reset(email)
        user.record_login()
        await self._users.update(user)
        await self._audit_logs.add(AuditLog.record(user.id, "User", user.id, "LOGIN"))

        return user, *await self._issue_tokens(user)

    async def refresh(self, refresh_token: str) -> tuple[User, str, str, int]:
        try:
            payload = decode_token(refresh_token, self._settings)
        except TokenError as exc:
            raise InvalidCredentialsError("Invalid or expired refresh token") from exc

        if payload.get("type") != "refresh" or "jti" not in payload:
            raise InvalidCredentialsError("Invalid refresh token")

        jti = payload["jti"]
        user_id = uuid.UUID(payload["sub"])

        stored = await self._refresh_tokens.get(jti)
        if stored is None:
            # Signature-valid but not allowlisted: rotated/revoked token reuse.
            # Kill every session for this user as a containment measure.
            await self._refresh_tokens.revoke_all_for_user(user_id)
            await self._audit_logs.add(
                AuditLog.record(
                    user_id, "User", user_id, "TOKEN_REUSE_DETECTED", {"jti": jti},
                    status=AuditStatus.FAILED,
                )
            )
            raise InvalidCredentialsError("Refresh token is no longer valid")

        user = await self._users.get_by_id(user_id)
        if user is None or not user.is_active():
            await self._refresh_tokens.revoke(jti)
            raise InvalidCredentialsError("User no longer active")

        # Rotation: the presented token dies with this use.
        await self._refresh_tokens.revoke(jti)
        await self._audit_logs.add(AuditLog.record(user.id, "User", user.id, "TOKEN_REFRESH"))

        return user, *await self._issue_tokens(user, rotated_from=jti)

    async def logout(self, user: User, refresh_token: str | None) -> None:
        """Revokes the presented refresh token, or every session of the user
        when no token is supplied (safer default)."""
        if refresh_token:
            try:
                payload = decode_token(refresh_token, self._settings)
            except TokenError:
                payload = {}
            jti = payload.get("jti")
            if jti and payload.get("sub") == str(user.id):
                await self._refresh_tokens.revoke(jti)
            else:
                await self._refresh_tokens.revoke_all_for_user(user.id)
        else:
            await self._refresh_tokens.revoke_all_for_user(user.id)
        await self._audit_logs.add(AuditLog.record(user.id, "User", user.id, "LOGOUT"))

    async def revoke_all_sessions(self, user_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        """For password changes / administrative disable."""
        await self._refresh_tokens.revoke_all_for_user(user_id)
        await self._audit_logs.add(
            AuditLog.record(actor_id, "User", user_id, "SESSIONS_REVOKED")
        )

    async def _record_failed_login(self, email: str) -> None:
        attempts = await self._login_attempts.record_failure(email)
        await self._audit_logs.add(
            AuditLog.record(
                None, "User", None, "LOGIN_FAILED", {"email": email}, status=AuditStatus.FAILED
            )
        )
        if attempts >= self._settings.max_failed_login_attempts:
            await self._audit_logs.add(
                AuditLog.record(
                    None, "User", None, "ACCOUNT_LOCKED", {"email": email}, status=AuditStatus.FAILED
                )
            )

    async def _issue_tokens(
        self, user: User, rotated_from: str | None = None
    ) -> tuple[str, str, int]:
        access_token = create_access_token(
            user_id=user.id,
            workspace_id=user.workspace_id,
            username=user.username,
            roles=user.role_names(),
            settings=self._settings,
        )
        jti = uuid.uuid4().hex
        refresh_token = create_refresh_token(user_id=user.id, jti=jti, settings=self._settings)
        await self._refresh_tokens.save(
            jti,
            user_id=user.id,
            workspace_id=user.workspace_id,
            ttl_seconds=self._settings.refresh_token_expire_days * 86400,
            rotated_from=rotated_from,
        )
        expires_in = self._settings.access_token_expire_minutes * 60
        return access_token, refresh_token, expires_in
