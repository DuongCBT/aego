from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from domain.entities.policy import Policy
from domain.value_objects.enums import PolicyStatus, Severity

# No formula for "Policy Health" is defined anywhere in docs/ (confirmed:
# the term does not appear in the doc set). This is a documented heuristic,
# not a spec-derived value - kept deliberately simple and legible rather
# than a multi-factor weighted score, so it is easy to explain and retune:
# health_score = % of the workspace's policies that are currently ACTIVE.
# A workspace stuck mostly in Draft/Review is "unhealthy" by this measure
# even if every Active policy is in perfect shape; staleness is reported
# alongside as a separate signal rather than folded into one opaque number.


@dataclass(slots=True, frozen=True)
class PolicyHealthResult:
    health_score: float  # 0-100
    total_policies: int
    by_status: dict[str, int]
    by_severity: dict[str, int]
    stale_active_policies: int


def calculate_policy_health(
    policies: list[Policy], *, stale_after_days: int, now: datetime | None = None
) -> PolicyHealthResult:
    reference = now or datetime.now(timezone.utc)
    stale_cutoff = reference - timedelta(days=stale_after_days)

    by_status: dict[str, int] = {status.value: 0 for status in PolicyStatus}
    by_severity: dict[str, int] = {severity.value: 0 for severity in Severity}
    stale_active_count = 0

    for policy in policies:
        by_status[policy.status.value] += 1
        by_severity[policy.severity.value] += 1
        if policy.status == PolicyStatus.ACTIVE and policy.updated_at < stale_cutoff:
            stale_active_count += 1

    total = len(policies)
    active_count = by_status[PolicyStatus.ACTIVE.value]
    health_score = round(100 * active_count / total, 2) if total else 0.0

    return PolicyHealthResult(
        health_score=health_score,
        total_policies=total,
        by_status=by_status,
        by_severity=by_severity,
        stale_active_policies=stale_active_count,
    )
