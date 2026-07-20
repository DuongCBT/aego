import uuid

import pytest

from application.services.auth_service import AuthService
from config.settings import Settings
from domain.entities.user import User
from domain.exceptions.errors import AccountLockedError, InvalidCredentialsError
from infrastructure.security.password_hasher import hash_password
from tests.fakes import (
    FakeAuditLogRepository,
    FakeLoginAttemptTracker,
    FakeRefreshTokenStore,
    FakeUserRepository,
)

PASSWORD = "CorrectHorse9!x"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        jwt_secret_key="unit-test-secret",
        max_failed_login_attempts=3,
        lockout_duration_minutes=15,
    )


@pytest.fixture
def user() -> User:
    return User.create(uuid.uuid4(), "alice", "alice@example.com", "Alice", hash_password(PASSWORD))


@pytest.fixture
def deps(user, settings):
    users = FakeUserRepository([user])
    audit = FakeAuditLogRepository()
    tokens = FakeRefreshTokenStore()
    attempts = FakeLoginAttemptTracker(settings.max_failed_login_attempts)
    service = AuthService(users, audit, tokens, attempts, settings)
    return service, audit, tokens, attempts


async def test_login_success_issues_tokens_and_audits(deps, user):
    service, audit, tokens, attempts = deps
    logged_in, access_token, refresh_token, expires_in = await service.login(
        user.email, PASSWORD
    )
    assert logged_in.id == user.id
    assert access_token and refresh_token
    assert expires_in > 0
    assert len(tokens.tokens) == 1
    assert "LOGIN" in audit.actions()
    assert user.last_login is not None


async def test_login_wrong_password_records_failure(deps, user):
    service, audit, tokens, attempts = deps
    with pytest.raises(InvalidCredentialsError):
        await service.login(user.email, "wrong-password-123")
    assert attempts.counts[user.email] == 1
    assert "LOGIN_FAILED" in audit.actions()
    assert not tokens.tokens


async def test_lockout_after_max_failures(deps, user, settings):
    service, audit, tokens, attempts = deps
    for _ in range(settings.max_failed_login_attempts):
        with pytest.raises(InvalidCredentialsError):
            await service.login(user.email, "wrong-password-123")
    assert "ACCOUNT_LOCKED" in audit.actions()
    # Even the correct password is rejected while locked.
    with pytest.raises(AccountLockedError):
        await service.login(user.email, PASSWORD)
    assert "LOGIN_BLOCKED_LOCKED" in audit.actions()


async def test_refresh_rotates_token(deps, user):
    service, audit, tokens, attempts = deps
    _, _, first_refresh, _ = await service.login(user.email, PASSWORD)
    first_jti = next(iter(tokens.tokens))

    _, _, second_refresh, _ = await service.refresh(first_refresh)
    assert second_refresh != first_refresh
    assert first_jti not in tokens.tokens          # old token revoked
    assert len(tokens.tokens) == 1                 # exactly the rotated one remains
    assert next(iter(tokens.tokens.values()))["rotated_from"] == first_jti
    assert "TOKEN_REFRESH" in audit.actions()


async def test_refresh_reuse_revokes_all_sessions(deps, user):
    service, audit, tokens, attempts = deps
    _, _, first_refresh, _ = await service.login(user.email, PASSWORD)
    await service.refresh(first_refresh)           # legitimate rotation
    with pytest.raises(InvalidCredentialsError):
        await service.refresh(first_refresh)       # replaying the dead token
    assert "TOKEN_REUSE_DETECTED" in audit.actions()
    assert not tokens.tokens                       # containment: every session revoked


async def test_logout_with_token_revokes_only_that_session(deps, user):
    service, audit, tokens, attempts = deps
    _, _, refresh_a, _ = await service.login(user.email, PASSWORD)
    await service.login(user.email, PASSWORD)      # second session
    assert len(tokens.tokens) == 2
    await service.logout(user, refresh_a)
    assert len(tokens.tokens) == 1
    assert "LOGOUT" in audit.actions()


async def test_logout_without_token_revokes_everything(deps, user):
    service, audit, tokens, attempts = deps
    await service.login(user.email, PASSWORD)
    await service.login(user.email, PASSWORD)
    await service.logout(user, None)
    assert not tokens.tokens
