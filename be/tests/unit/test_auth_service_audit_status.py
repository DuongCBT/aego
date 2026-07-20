import uuid
from datetime import datetime, timezone

import pytest

from application.services.auth_service import AuthService
from config.settings import Settings
from domain.entities.user import User
from domain.exceptions.errors import AccountLockedError, InvalidCredentialsError
from domain.value_objects.audit import AuditStatus
from domain.value_objects.enums import UserStatus
from infrastructure.security.password_hasher import hash_password
from tests.fakes import (
    FakeAuditLogRepository,
    FakeLoginAttemptTracker,
    FakeRefreshTokenStore,
    FakeUserRepository,
)

WORKSPACE_ID = uuid.uuid4()


def _settings() -> Settings:
    return Settings(max_failed_login_attempts=3)


def _user(email: str, password: str) -> User:
    now = datetime.now(timezone.utc)
    return User(
        id=uuid.uuid4(), workspace_id=WORKSPACE_ID, username=email.split("@")[0], email=email,
        full_name="Test User", password_hash=hash_password(password), status=UserStatus.ACTIVE,
        created_at=now, updated_at=now,
    )


@pytest.fixture
def service_ctx():
    user = _user("alice@example.com", "correct-password")
    users = FakeUserRepository([user])
    audit = FakeAuditLogRepository()
    tokens = FakeRefreshTokenStore()
    attempts = FakeLoginAttemptTracker(max_attempts=3)
    service = AuthService(users, audit, tokens, attempts, _settings())
    return service, user, audit


async def test_wrong_password_records_failed_status(service_ctx):
    service, user, audit = service_ctx
    with pytest.raises(InvalidCredentialsError):
        await service.login(user.email, "wrong-password")

    failed_entries = [e for e in audit.entries if e.action == "LOGIN_FAILED"]
    assert len(failed_entries) == 1
    assert failed_entries[0].status == AuditStatus.FAILED


async def test_lockout_after_max_attempts_records_failed_status(service_ctx):
    service, user, audit = service_ctx
    for _ in range(3):
        with pytest.raises(InvalidCredentialsError):
            await service.login(user.email, "wrong-password")

    locked_entries = [e for e in audit.entries if e.action == "ACCOUNT_LOCKED"]
    assert len(locked_entries) == 1
    assert locked_entries[0].status == AuditStatus.FAILED


async def test_login_while_locked_records_denied_status(service_ctx):
    service, user, audit = service_ctx
    for _ in range(3):
        with pytest.raises(InvalidCredentialsError):
            await service.login(user.email, "wrong-password")

    with pytest.raises(AccountLockedError):
        await service.login(user.email, "correct-password")

    blocked_entries = [e for e in audit.entries if e.action == "LOGIN_BLOCKED_LOCKED"]
    assert len(blocked_entries) == 1
    assert blocked_entries[0].status == AuditStatus.DENIED


async def test_successful_login_records_success_status(service_ctx):
    service, user, audit = service_ctx
    await service.login(user.email, "correct-password")

    login_entries = [e for e in audit.entries if e.action == "LOGIN"]
    assert len(login_entries) == 1
    assert login_entries[0].status == AuditStatus.SUCCESS
