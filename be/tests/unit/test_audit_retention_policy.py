from datetime import datetime, timezone

from domain.services.audit_retention_policy import compute_cutoff, retention_days_for
from domain.value_objects.audit import AuditEventType


def test_authentication_retention_is_two_years():
    assert retention_days_for(AuditEventType.AUTHENTICATION) == 730


def test_security_retention_is_five_years():
    assert retention_days_for(AuditEventType.SECURITY) == 1825


def test_policy_retention_is_permanent():
    assert retention_days_for(AuditEventType.POLICY) is None


def test_compliance_retention_is_permanent():
    assert retention_days_for(AuditEventType.COMPLIANCE) is None


def test_all_event_types_have_a_mapping():
    for event_type in AuditEventType:
        # Must not raise KeyError - every category needs an explicit policy.
        retention_days_for(event_type)


def test_compute_cutoff_for_finite_category():
    now = datetime(2026, 7, 13, tzinfo=timezone.utc)
    cutoff = compute_cutoff(AuditEventType.AUTHENTICATION, now=now)
    assert cutoff is not None
    assert (now - cutoff).days == 730


def test_compute_cutoff_for_permanent_category_is_none():
    assert compute_cutoff(AuditEventType.POLICY) is None
