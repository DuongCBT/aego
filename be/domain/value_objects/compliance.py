from enum import StrEnum


class ControlCategory(StrEnum):
    """docs/03-domain/03-compliance-domain.md §7."""

    PREVENTIVE = "PREVENTIVE"
    DETECTIVE = "DETECTIVE"
    CORRECTIVE = "CORRECTIVE"
    COMPENSATING = "COMPENSATING"


class ComplianceStatus(StrEnum):
    """Result of mapping one PolicyVersion against one Requirement/Article
    (policy_compliance.status). docs/03-domain/03-compliance-domain.md §10."""

    COMPLIANT = "COMPLIANT"
    PARTIALLY_COMPLIANT = "PARTIALLY_COMPLIANT"
    NON_COMPLIANT = "NON_COMPLIANT"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class AssessmentType(StrEnum):
    AUTOMATIC = "AUTOMATIC"
    MANUAL = "MANUAL"
    HYBRID = "HYBRID"


class AssessmentRunStatus(StrEnum):
    """Process status of a ComplianceAssessment (compliance_assessments.status
    CHECK constraint in V3__compliance_tables.sql). Distinct from
    ComplianceStatus: this tracks whether the *run itself* finished, not the
    compliance verdict it produced — see ComplianceScoreResult for the
    latter, which is a derived value never persisted on this row."""

    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class GapStatus(StrEnum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    ACCEPTED = "ACCEPTED"


class EvidenceType(StrEnum):
    AUTOMATIC = "AUTOMATIC"
    MANUAL = "MANUAL"


class TemplateStatus(StrEnum):
    """docs/03-domain/03-compliance-domain.md §8: 'Templates are immutable
    after publication.'"""

    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"
