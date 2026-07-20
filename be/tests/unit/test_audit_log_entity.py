import uuid

from domain.entities.audit_log import AuditLog
from domain.value_objects.audit import AuditEventType, AuditStatus


def test_record_defaults_status_success():
    entry = AuditLog.record(uuid.uuid4(), "Policy", uuid.uuid4(), "POLICY_CREATED")
    assert entry.status == AuditStatus.SUCCESS


def test_record_infers_event_type_from_classifier_by_default():
    entry = AuditLog.record(uuid.uuid4(), "Policy", uuid.uuid4(), "POLICY_CREATED")
    assert entry.event_type == AuditEventType.POLICY


def test_record_explicit_event_type_overrides_classifier():
    entry = AuditLog.record(
        uuid.uuid4(), "Policy", uuid.uuid4(), "POLICY_CREATED", event_type=AuditEventType.SECURITY
    )
    assert entry.event_type == AuditEventType.SECURITY


def test_record_explicit_status_is_kept():
    entry = AuditLog.record(
        None, "User", None, "LOGIN_FAILED", {"email": "a@b.com"}, status=AuditStatus.FAILED
    )
    assert entry.status == AuditStatus.FAILED


def test_record_new_enrichment_fields_default_to_none():
    entry = AuditLog.record(uuid.uuid4(), "Policy", uuid.uuid4(), "POLICY_CREATED")
    assert entry.workspace_id is None
    assert entry.session_id is None
    assert entry.ip_address is None
    assert entry.user_agent is None
    assert entry.correlation_id is None


def test_record_accepts_explicit_enrichment_fields():
    workspace_id = uuid.uuid4()
    entry = AuditLog.record(
        uuid.uuid4(), "Policy", uuid.uuid4(), "POLICY_CREATED",
        workspace_id=workspace_id, session_id="sess-1", ip_address="10.0.0.1",
        user_agent="pytest", correlation_id="corr-1",
    )
    assert entry.workspace_id == workspace_id
    assert entry.session_id == "sess-1"
    assert entry.ip_address == "10.0.0.1"
    assert entry.user_agent == "pytest"
    assert entry.correlation_id == "corr-1"


def test_record_backward_compatible_positional_call():
    """The pre-existing call shape used by ~20 call sites across the
    codebase must keep working unchanged."""
    entry = AuditLog.record(uuid.uuid4(), "Policy", uuid.uuid4(), "POLICY_CREATED", {"name": "x"})
    assert entry.detail == {"name": "x"}
