from enum import StrEnum


class WorkspaceStatus(StrEnum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"


class UserStatus(StrEnum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class Severity(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class PolicyStatus(StrEnum):
    """Operational status of a Policy as a whole (its current business state)."""

    DRAFT = "DRAFT"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    ARCHIVED = "ARCHIVED"


class PolicyVersionStatus(StrEnum):
    """Lifecycle status of a single immutable PolicyVersion snapshot."""

    DRAFT = "DRAFT"
    REVIEW = "REVIEW"
    APPROVED = "APPROVED"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


# Policy.status transitions allowed by the domain (docs/03-domain/02-policy-lifecycle.md)
POLICY_STATUS_TRANSITIONS: dict[PolicyStatus, tuple[PolicyStatus, ...]] = {
    PolicyStatus.DRAFT: (PolicyStatus.IN_REVIEW,),
    PolicyStatus.IN_REVIEW: (PolicyStatus.APPROVED, PolicyStatus.DRAFT),
    PolicyStatus.APPROVED: (PolicyStatus.ACTIVE,),
    PolicyStatus.ACTIVE: (PolicyStatus.SUSPENDED, PolicyStatus.ARCHIVED),
    PolicyStatus.SUSPENDED: (PolicyStatus.ACTIVE, PolicyStatus.ARCHIVED),
    PolicyStatus.ARCHIVED: (PolicyStatus.DRAFT,),  # restore creates a new Draft
}
