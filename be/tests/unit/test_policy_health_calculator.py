import uuid
from datetime import datetime, timedelta, timezone

from domain.entities.policy import Policy
from domain.services.policy_health_calculator import calculate_policy_health
from domain.value_objects.enums import PolicyStatus, Severity

WORKSPACE_ID = uuid.uuid4()
OWNER_ID = uuid.uuid4()


def _policy(status: PolicyStatus, severity: Severity = Severity.MEDIUM, *, updated_days_ago: int = 0) -> Policy:
    policy = Policy.create(WORKSPACE_ID, f"Policy {uuid.uuid4()}", None, severity, OWNER_ID)
    policy.status = status
    policy.updated_at = datetime.now(timezone.utc) - timedelta(days=updated_days_ago)
    return policy


def test_empty_workspace_has_zero_health_score():
    result = calculate_policy_health([], stale_after_days=90)
    assert result.health_score == 0.0
    assert result.total_policies == 0


def test_health_score_is_percentage_of_active_policies():
    policies = [
        _policy(PolicyStatus.ACTIVE),
        _policy(PolicyStatus.ACTIVE),
        _policy(PolicyStatus.DRAFT),
        _policy(PolicyStatus.ARCHIVED),
    ]
    result = calculate_policy_health(policies, stale_after_days=90)
    assert result.health_score == 50.0
    assert result.total_policies == 4


def test_all_active_gives_full_score():
    policies = [_policy(PolicyStatus.ACTIVE) for _ in range(3)]
    result = calculate_policy_health(policies, stale_after_days=90)
    assert result.health_score == 100.0


def test_by_status_breakdown():
    policies = [_policy(PolicyStatus.ACTIVE), _policy(PolicyStatus.DRAFT), _policy(PolicyStatus.DRAFT)]
    result = calculate_policy_health(policies, stale_after_days=90)
    assert result.by_status["ACTIVE"] == 1
    assert result.by_status["DRAFT"] == 2
    assert result.by_status["ARCHIVED"] == 0


def test_by_severity_breakdown():
    policies = [_policy(PolicyStatus.ACTIVE, Severity.CRITICAL), _policy(PolicyStatus.ACTIVE, Severity.LOW)]
    result = calculate_policy_health(policies, stale_after_days=90)
    assert result.by_severity["CRITICAL"] == 1
    assert result.by_severity["LOW"] == 1


def test_stale_active_policy_is_counted():
    fresh = _policy(PolicyStatus.ACTIVE, updated_days_ago=1)
    stale = _policy(PolicyStatus.ACTIVE, updated_days_ago=200)
    result = calculate_policy_health([fresh, stale], stale_after_days=90)
    assert result.stale_active_policies == 1


def test_stale_non_active_policy_is_not_counted():
    stale_draft = _policy(PolicyStatus.DRAFT, updated_days_ago=200)
    result = calculate_policy_health([stale_draft], stale_after_days=90)
    assert result.stale_active_policies == 0


def test_stale_does_not_affect_health_score():
    # health_score is purely % active; staleness is a separate signal.
    stale_active = _policy(PolicyStatus.ACTIVE, updated_days_ago=200)
    result = calculate_policy_health([stale_active], stale_after_days=90)
    assert result.health_score == 100.0
    assert result.stale_active_policies == 1
