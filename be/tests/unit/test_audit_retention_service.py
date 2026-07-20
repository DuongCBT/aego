import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from application.services.audit_retention_service import AuditRetentionService
from domain.entities.audit_log import AuditLog
from domain.services.audit_retention_policy import RETENTION_DAYS_BY_EVENT_TYPE
from domain.value_objects.audit import AuditEventType
from tests.fakes import FakeAuditLogRepository, FakeFileStorage

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


def _entry(event_type: AuditEventType, *, age_days: int, workspace_id=WORKSPACE_ID) -> AuditLog:
    entry = AuditLog.record(
        ACTOR_ID, "Something", None, "SOMETHING_HAPPENED", workspace_id=workspace_id, event_type=event_type
    )
    entry.created_at = datetime.now(timezone.utc) - timedelta(days=age_days)
    return entry


@pytest.fixture
def service_ctx():
    audit = FakeAuditLogRepository()
    storage = FakeFileStorage()
    service = AuditRetentionService(audit, storage)
    return service, audit, storage


async def test_get_policy_matches_registry(service_ctx):
    service, *_ = service_ctx
    assert service.get_policy() == RETENTION_DAYS_BY_EVENT_TYPE


async def test_expired_authentication_entry_is_archived_and_removed(service_ctx):
    service, audit, storage = service_ctx
    expired = _entry(AuditEventType.AUTHENTICATION, age_days=800)
    fresh = _entry(AuditEventType.AUTHENTICATION, age_days=1)
    await audit.add(expired)
    await audit.add(fresh)

    results = await service.archive_and_purge_expired(ACTOR_ID)

    assert results["AUTHENTICATION"]["archived_count"] == 1
    remaining_ids = {e.id for e in audit.entries}
    assert expired.id not in remaining_ids
    assert fresh.id in remaining_ids
    assert len(storage.saved) == 1


async def test_archived_entry_content_is_preserved_in_archive_file(service_ctx):
    service, audit, storage = service_ctx
    expired = _entry(AuditEventType.SECURITY, age_days=2000)
    await audit.add(expired)

    await service.archive_and_purge_expired(ACTOR_ID)

    archived_payload = json.loads(next(iter(storage.saved.values())))
    assert archived_payload[0]["id"] == str(expired.id)
    assert archived_payload[0]["action"] == "SOMETHING_HAPPENED"


async def test_permanent_category_is_never_purged_even_if_ancient(service_ctx):
    service, audit, storage = service_ctx
    ancient_policy_entry = _entry(AuditEventType.POLICY, age_days=10_000)
    await audit.add(ancient_policy_entry)

    results = await service.archive_and_purge_expired(ACTOR_ID)

    assert "POLICY" not in results
    assert ancient_policy_entry.id in {e.id for e in audit.entries}
    assert len(storage.saved) == 0


async def test_purge_writes_an_audit_entry_for_itself(service_ctx):
    service, audit, storage = service_ctx
    await audit.add(_entry(AuditEventType.AI, age_days=800))

    await service.archive_and_purge_expired(ACTOR_ID)

    assert "AUDIT_LOG_RETENTION_PURGED" in audit.actions()


async def test_no_purge_entry_written_when_nothing_expired(service_ctx):
    service, audit, storage = service_ctx
    await audit.add(_entry(AuditEventType.AUTHENTICATION, age_days=1))

    await service.archive_and_purge_expired(ACTOR_ID)

    assert "AUDIT_LOG_RETENTION_PURGED" not in audit.actions()


async def test_entries_without_workspace_id_archive_under_system_bucket(service_ctx):
    service, audit, storage = service_ctx
    system_entry = _entry(AuditEventType.SECURITY, age_days=2000, workspace_id=None)
    await audit.add(system_entry)

    await service.archive_and_purge_expired(ACTOR_ID)

    saved_path = next(iter(storage.saved))
    assert "system" in saved_path
