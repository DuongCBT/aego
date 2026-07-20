import uuid

import pytest

from application.services.user_service import UNSET, UserService
from domain.entities.department import Department
from domain.entities.user import Role, User
from domain.exceptions.errors import (
    BusinessRuleViolationError,
    DuplicateEntityError,
    EntityNotFoundError,
)
from domain.value_objects.enums import UserStatus
from infrastructure.security.password_hasher import hash_password
from tests.fakes import (
    FakeAuditLogRepository,
    FakeDepartmentRepository,
    FakeRefreshTokenStore,
    FakeRoleRepository,
    FakeUserRepository,
)

WORKSPACE_ID = uuid.uuid4()
PASSWORD = "StrongPass12!x"

# Hash once per module: Argon2 is deliberately slow, and every created user
# can share the same hash in these tests.
PASSWORD_HASH = hash_password(PASSWORD)


@pytest.fixture
def viewer_role() -> Role:
    return Role(id=uuid.uuid4(), name="Viewer", description=None, permissions=[])


@pytest.fixture
def department() -> Department:
    return Department.create(WORKSPACE_ID, "Engineering")


@pytest.fixture
def admin() -> User:
    return User.create(WORKSPACE_ID, "admin", "admin@example.com", "Admin", PASSWORD_HASH)


@pytest.fixture
def service_ctx(admin, viewer_role, department):
    users = FakeUserRepository([admin], roles=[viewer_role])
    audit = FakeAuditLogRepository()
    roles = FakeRoleRepository([viewer_role])
    departments = FakeDepartmentRepository([department])
    tokens = FakeRefreshTokenStore()
    service = UserService(users, audit, roles, departments, tokens)
    return service, users, audit, departments, tokens


async def test_create_user_with_department_and_roles(service_ctx, admin, viewer_role, department):
    service, users, audit, departments, tokens = service_ctx
    user = await service.create_user(
        workspace_id=WORKSPACE_ID,
        username="bob",
        email="bob@example.com",
        full_name="Bob",
        password=PASSWORD,
        created_by=admin.id,
        department_id=department.id,
        role_ids=[viewer_role.id],
    )
    assert user.department_id == department.id
    assert user.role_names() == ["Viewer"]
    assert "USER_CREATED" in audit.actions()


async def test_create_user_duplicate_email_rejected(service_ctx, admin):
    service, *_ = service_ctx
    with pytest.raises(DuplicateEntityError):
        await service.create_user(
            workspace_id=WORKSPACE_ID,
            username="other",
            email=admin.email,
            full_name="Other",
            password=PASSWORD,
            created_by=admin.id,
        )


async def test_create_user_unknown_department_rejected(service_ctx, admin):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.create_user(
            workspace_id=WORKSPACE_ID,
            username="bob",
            email="bob@example.com",
            full_name="Bob",
            password=PASSWORD,
            created_by=admin.id,
            department_id=uuid.uuid4(),
        )


async def test_update_user_department_unassign(service_ctx, admin, department):
    service, users, audit, *_ = service_ctx
    user = await service.create_user(
        workspace_id=WORKSPACE_ID,
        username="bob",
        email="bob@example.com",
        full_name="Bob",
        password=PASSWORD,
        created_by=admin.id,
        department_id=department.id,
    )
    updated = await service.update_user(
        WORKSPACE_ID, user.id, admin.id, department_id=None
    )
    assert updated.department_id is None
    assert "USER_UPDATED" in audit.actions()

    # UNSET sentinel keeps the current value
    kept = await service.update_user(
        WORKSPACE_ID, user.id, admin.id, full_name="Bobby", department_id=UNSET
    )
    assert kept.full_name == "Bobby"
    assert kept.department_id is None


async def test_disable_user_revokes_sessions(service_ctx, admin):
    service, users, audit, departments, tokens = service_ctx
    user = await service.create_user(
        workspace_id=WORKSPACE_ID,
        username="bob",
        email="bob@example.com",
        full_name="Bob",
        password=PASSWORD,
        created_by=admin.id,
    )
    await tokens.save(
        "jti-1", user_id=user.id, workspace_id=WORKSPACE_ID, ttl_seconds=60
    )
    disabled = await service.disable_user(WORKSPACE_ID, user.id, admin.id)
    assert disabled.status == UserStatus.DISABLED
    assert not tokens.tokens
    assert "USER_DISABLED" in audit.actions()

    enabled = await service.enable_user(WORKSPACE_ID, user.id, admin.id)
    assert enabled.status == UserStatus.ACTIVE


async def test_cannot_disable_or_delete_self(service_ctx, admin):
    service, *_ = service_ctx
    with pytest.raises(BusinessRuleViolationError):
        await service.disable_user(WORKSPACE_ID, admin.id, admin.id)
    with pytest.raises(BusinessRuleViolationError):
        await service.delete_user(WORKSPACE_ID, admin.id, admin.id)


async def test_delete_user_is_soft_and_hides_user(service_ctx, admin):
    service, users, audit, *_ = service_ctx
    user = await service.create_user(
        workspace_id=WORKSPACE_ID,
        username="bob",
        email="bob@example.com",
        full_name="Bob",
        password=PASSWORD,
        created_by=admin.id,
    )
    await service.delete_user(WORKSPACE_ID, user.id, admin.id)
    with pytest.raises(EntityNotFoundError):
        await service.get_user(WORKSPACE_ID, user.id)
    # Historical row survives (BR-USER-005) - only lookups exclude it.
    raw = users.raw_get(user.id)
    assert raw is not None and raw.deleted_at is not None
    assert "USER_DELETED" in audit.actions()


async def test_assign_and_remove_role(service_ctx, admin, viewer_role):
    service, users, audit, *_ = service_ctx
    user = await service.create_user(
        workspace_id=WORKSPACE_ID,
        username="bob",
        email="bob@example.com",
        full_name="Bob",
        password=PASSWORD,
        created_by=admin.id,
    )
    assigned = await service.assign_role(WORKSPACE_ID, user.id, viewer_role.id, admin.id)
    assert assigned.role_names() == ["Viewer"]
    assert "ROLE_ASSIGNED" in audit.actions()

    removed = await service.remove_role(WORKSPACE_ID, user.id, viewer_role.id, admin.id)
    assert removed.role_names() == []
    assert "ROLE_REMOVED" in audit.actions()


async def test_assign_unknown_role_rejected(service_ctx, admin):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.assign_role(WORKSPACE_ID, admin.id, uuid.uuid4(), admin.id)


async def test_list_users_filters(service_ctx, admin, department):
    service, *_ = service_ctx
    await service.create_user(
        workspace_id=WORKSPACE_ID,
        username="bob",
        email="bob@example.com",
        full_name="Bob Builder",
        password=PASSWORD,
        created_by=admin.id,
        department_id=department.id,
    )
    by_search, total = await service.list_users(WORKSPACE_ID, search="builder")
    assert total == 1 and by_search[0].username == "bob"

    by_dept, total = await service.list_users(WORKSPACE_ID, department_id=department.id)
    assert total == 1

    all_users, total = await service.list_users(WORKSPACE_ID)
    assert total == 2
