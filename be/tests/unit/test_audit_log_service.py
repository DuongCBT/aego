import uuid
from datetime import datetime, timedelta, timezone

import pytest

from application.services.audit_log_service import AuditLogService
from domain.entities.audit_log import AuditLog
from domain.value_objects.audit import AuditEventType, AuditStatus
from tests.fakes import FakeAuditLogRepository

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
USER_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    repo = FakeAuditLogRepository()
    service = AuditLogService(repo)
    return service, repo


async def test_filters_by_workspace(service_ctx):
    service, repo = service_ctx
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID))
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=OTHER_WORKSPACE_ID))

    items, total = await service.list_audit_logs(WORKSPACE_ID)

    assert total == 1
    assert items[0].workspace_id == WORKSPACE_ID


async def test_filters_by_event_type(service_ctx):
    service, repo = service_ctx
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID))
    await repo.add(AuditLog.record(USER_ID, "User", None, "LOGIN", workspace_id=WORKSPACE_ID))

    items, total = await service.list_audit_logs(WORKSPACE_ID, event_type=AuditEventType.AUTHENTICATION)

    assert total == 1
    assert items[0].action == "LOGIN"


async def test_filters_by_status(service_ctx):
    service, repo = service_ctx
    await repo.add(
        AuditLog.record(None, "User", None, "LOGIN_FAILED", workspace_id=WORKSPACE_ID, status=AuditStatus.FAILED)
    )
    await repo.add(AuditLog.record(USER_ID, "User", None, "LOGIN", workspace_id=WORKSPACE_ID))

    items, total = await service.list_audit_logs(WORKSPACE_ID, status=AuditStatus.FAILED)

    assert total == 1
    assert items[0].action == "LOGIN_FAILED"


async def test_filters_by_date_range(service_ctx):
    service, repo = service_ctx
    old_entry = AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID)
    old_entry.created_at = datetime.now(timezone.utc) - timedelta(days=10)
    await repo.add(old_entry)
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_UPDATED", workspace_id=WORKSPACE_ID))

    items, total = await service.list_audit_logs(
        WORKSPACE_ID, date_from=datetime.now(timezone.utc) - timedelta(days=1)
    )

    assert total == 1
    assert items[0].action == "POLICY_UPDATED"


async def test_filters_by_user_id(service_ctx):
    service, repo = service_ctx
    other_user = uuid.uuid4()
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID))
    await repo.add(AuditLog.record(other_user, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID))

    items, total = await service.list_audit_logs(WORKSPACE_ID, user_id=USER_ID)

    assert total == 1
    assert items[0].user_id == USER_ID


async def test_user_activity_includes_authentication_and_authorization(service_ctx):
    service, repo = service_ctx
    await repo.add(AuditLog.record(USER_ID, "User", None, "LOGIN", workspace_id=WORKSPACE_ID))
    await repo.add(AuditLog.record(USER_ID, "User", None, "PERMISSION_DENIED", workspace_id=WORKSPACE_ID))
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID))

    items, total = await service.get_user_activity(WORKSPACE_ID)

    assert total == 2
    assert {item.action for item in items} == {"LOGIN", "PERMISSION_DENIED"}


async def test_policy_activity_includes_policy_version_and_builder(service_ctx):
    service, repo = service_ctx
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID))
    await repo.add(
        AuditLog.record(
            USER_ID, "PolicyVersion", None, "VERSION_RESTORED", workspace_id=WORKSPACE_ID,
            event_type=AuditEventType.VERSION,
        )
    )
    await repo.add(AuditLog.record(USER_ID, "User", None, "LOGIN", workspace_id=WORKSPACE_ID))

    items, total = await service.get_policy_activity(WORKSPACE_ID)

    assert total == 2
    assert {item.action for item in items} == {"POLICY_CREATED", "VERSION_RESTORED"}


async def test_policy_activity_narrows_by_entity_type(service_ctx):
    service, repo = service_ctx
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID))
    await repo.add(
        AuditLog.record(
            USER_ID, "PolicyVersion", None, "VERSION_RESTORED", workspace_id=WORKSPACE_ID,
            event_type=AuditEventType.VERSION,
        )
    )

    items, total = await service.get_policy_activity(WORKSPACE_ID, entity_type="Policy")

    assert total == 1
    assert items[0].action == "POLICY_CREATED"


async def test_ai_activity_only_returns_ai_events(service_ctx):
    service, repo = service_ctx
    await repo.add(AuditLog.record(USER_ID, "AIConversation", None, "AI_CHAT_MESSAGE_SENT", workspace_id=WORKSPACE_ID))
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID))

    items, total = await service.get_ai_activity(WORKSPACE_ID)

    assert total == 1
    assert items[0].action == "AI_CHAT_MESSAGE_SENT"


async def test_export_returns_all_matching_entries(service_ctx):
    service, repo = service_ctx
    for i in range(5):
        await repo.add(AuditLog.record(USER_ID, "Policy", None, f"POLICY_ACTION_{i}", workspace_id=WORKSPACE_ID))

    exported = await service.export_audit_logs(WORKSPACE_ID)

    assert len(exported) == 5


async def test_export_respects_max_rows_cap(service_ctx):
    service, repo = service_ctx
    for i in range(5):
        await repo.add(AuditLog.record(USER_ID, "Policy", None, f"POLICY_ACTION_{i}", workspace_id=WORKSPACE_ID))

    exported = await service.export_audit_logs(WORKSPACE_ID, max_rows=2)

    assert len(exported) == 2


async def test_export_excludes_other_workspaces(service_ctx):
    service, repo = service_ctx
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=WORKSPACE_ID))
    await repo.add(AuditLog.record(USER_ID, "Policy", None, "POLICY_CREATED", workspace_id=OTHER_WORKSPACE_ID))

    exported = await service.export_audit_logs(WORKSPACE_ID)

    assert len(exported) == 1
