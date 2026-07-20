import uuid

import pytest

from application.services.department_service import DepartmentService
from domain.exceptions.errors import (
    BusinessRuleViolationError,
    DuplicateEntityError,
    EntityNotFoundError,
)
from tests.fakes import FakeAuditLogRepository, FakeDepartmentRepository

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    departments = FakeDepartmentRepository()
    audit = FakeAuditLogRepository()
    return DepartmentService(departments, audit), departments, audit


async def test_create_and_list(service_ctx):
    service, departments, audit = service_ctx
    created = await service.create_department(
        WORKSPACE_ID, ACTOR_ID, name="Engineering", description="R&D"
    )
    assert created.name == "Engineering"
    assert "DEPARTMENT_CREATED" in audit.actions()

    listed = await service.list_departments(WORKSPACE_ID)
    assert [d.name for d in listed] == ["Engineering"]


async def test_duplicate_name_rejected(service_ctx):
    service, *_ = service_ctx
    await service.create_department(WORKSPACE_ID, ACTOR_ID, name="Engineering")
    with pytest.raises(DuplicateEntityError):
        await service.create_department(WORKSPACE_ID, ACTOR_ID, name="Engineering")


async def test_rename_checks_duplicates(service_ctx):
    service, *_ = service_ctx
    await service.create_department(WORKSPACE_ID, ACTOR_ID, name="Engineering")
    hr = await service.create_department(WORKSPACE_ID, ACTOR_ID, name="HR")
    with pytest.raises(DuplicateEntityError):
        await service.update_department(WORKSPACE_ID, hr.id, ACTOR_ID, name="Engineering")
    renamed = await service.update_department(
        WORKSPACE_ID, hr.id, ACTOR_ID, name="People Ops"
    )
    assert renamed.name == "People Ops"


async def test_delete_blocked_while_users_assigned(service_ctx):
    service, departments, audit = service_ctx
    dept = await service.create_department(WORKSPACE_ID, ACTOR_ID, name="Engineering")
    departments.user_counts[dept.id] = 3
    with pytest.raises(BusinessRuleViolationError):
        await service.delete_department(WORKSPACE_ID, dept.id, ACTOR_ID)

    departments.user_counts[dept.id] = 0
    await service.delete_department(WORKSPACE_ID, dept.id, ACTOR_ID)
    assert "DEPARTMENT_DELETED" in audit.actions()
    with pytest.raises(EntityNotFoundError):
        await service.get_department(WORKSPACE_ID, dept.id)


async def test_workspace_isolation(service_ctx):
    service, *_ = service_ctx
    dept = await service.create_department(WORKSPACE_ID, ACTOR_ID, name="Engineering")
    with pytest.raises(EntityNotFoundError):
        await service.get_department(uuid.uuid4(), dept.id)
