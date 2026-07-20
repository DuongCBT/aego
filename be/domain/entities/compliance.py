import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal

from domain.exceptions.errors import InvalidStateTransitionError
from domain.value_objects.compliance import (
    AssessmentRunStatus,
    AssessmentType,
    ComplianceStatus,
    ControlCategory,
    EvidenceType,
    GapStatus,
    TemplateStatus,
)
from domain.value_objects.enums import Severity

# -- Reference catalog (read-only for end users) ------------------------------


@dataclass(slots=True, frozen=True)
class ComplianceFramework:
    """A Regulation or security standard (docs §5). Read-only: maintained by
    seed/admin tooling, never mutated through this module's API."""

    id: uuid.UUID
    code: str
    name: str
    country: str | None
    version: str | None
    effective_date: date | None
    description: str | None
    source_url: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class ComplianceArticle:
    """A Requirement within a Framework (docs §6)."""

    id: uuid.UUID
    framework_id: uuid.UUID
    article_number: str
    title: str
    description: str | None
    priority: Severity | None
    category: str | None
    keywords: list[str]
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class ComplianceControl:
    """A technical/organizational measure satisfying one Article (docs §7)."""

    id: uuid.UUID
    article_id: uuid.UUID
    name: str
    category: ControlCategory
    severity: Severity | None
    implementation_type: str | None
    description: str | None
    created_at: datetime
    updated_at: datetime


# -- Template ------------------------------------------------------------


@dataclass(slots=True)
class TemplateRule:
    """One pre-filled condition+action pair. Reuses the Builder/Rule Engine
    vocabulary (domain/value_objects/builder.py) so applying a template can
    compile each rule straight into a Builder graph node."""

    id: uuid.UUID
    template_id: uuid.UUID
    name: str
    field: str
    operator: str
    value: str
    data_type: str
    action_kind: str
    action_config: dict
    priority: int = 100
    display_order: int = 0


@dataclass(slots=True)
class ComplianceTemplate:
    """Reusable implementation blueprint (docs §8). Immutable once PUBLISHED."""

    id: uuid.UUID
    name: str
    version: int
    status: TemplateStatus
    industry: str | None
    description: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def create(cls, name: str, industry: str | None, description: str | None) -> "ComplianceTemplate":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(), name=name, version=1, status=TemplateStatus.DRAFT,
            industry=industry, description=description, created_at=now, updated_at=now,
        )

    def publish(self) -> None:
        if self.status != TemplateStatus.DRAFT:
            raise InvalidStateTransitionError(
                f"Template cannot be published from {self.status}"
            )
        self.status = TemplateStatus.PUBLISHED
        self.updated_at = datetime.now(timezone.utc)

    def archive(self) -> None:
        if self.status != TemplateStatus.PUBLISHED:
            raise InvalidStateTransitionError(
                f"Template cannot be archived from {self.status}"
            )
        self.status = TemplateStatus.ARCHIVED
        self.updated_at = datetime.now(timezone.utc)

    def is_editable(self) -> bool:
        return self.status == TemplateStatus.DRAFT


# -- Mapping (Policy <-> Requirement) -----------------------------------


@dataclass(slots=True, frozen=True)
class PolicyComplianceMapping:
    """Append-only analysis result: does this PolicyVersion satisfy this
    Article? (policy_compliance table — docs §9). A new analysis inserts a
    new row rather than mutating history, so this entity has no update
    method by design."""

    id: uuid.UUID
    policy_version_id: uuid.UUID
    compliance_article_id: uuid.UUID
    status: ComplianceStatus
    confidence: Decimal | None
    recommendation: str | None
    created_at: datetime
    created_by: uuid.UUID | None

    @classmethod
    def create(
        cls,
        policy_version_id: uuid.UUID,
        compliance_article_id: uuid.UUID,
        status: ComplianceStatus,
        *,
        confidence: Decimal | None = None,
        recommendation: str | None = None,
        created_by: uuid.UUID | None = None,
    ) -> "PolicyComplianceMapping":
        return cls(
            id=uuid.uuid4(), policy_version_id=policy_version_id,
            compliance_article_id=compliance_article_id, status=status,
            confidence=confidence, recommendation=recommendation,
            created_at=datetime.now(timezone.utc), created_by=created_by,
        )


# -- Assessment / Gap -----------------------------------------------------


@dataclass(slots=True)
class ComplianceAssessment:
    """A point-in-time evaluation run of a Workspace against a Framework
    (docs §10). `status` tracks the run's own lifecycle (RUNNING/COMPLETED/
    FAILED); the compliance verdict it produces is a derived
    ComplianceScoreResult, never stored back onto this row (docs §13:
    'Compliance Scores are derived values and cannot be edited manually')."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    framework_id: uuid.UUID
    assessment_date: datetime
    assessment_type: AssessmentType
    score: Decimal | None
    status: AssessmentRunStatus
    created_at: datetime
    updated_at: datetime
    created_by: uuid.UUID | None

    @classmethod
    def start(
        cls, workspace_id: uuid.UUID, framework_id: uuid.UUID, actor_id: uuid.UUID,
        assessment_type: AssessmentType = AssessmentType.AUTOMATIC,
    ) -> "ComplianceAssessment":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(), workspace_id=workspace_id, framework_id=framework_id,
            assessment_date=now, assessment_type=assessment_type, score=None,
            status=AssessmentRunStatus.RUNNING, created_at=now, updated_at=now,
            created_by=actor_id,
        )

    def complete(self, score: Decimal) -> None:
        if self.status != AssessmentRunStatus.RUNNING:
            raise InvalidStateTransitionError(
                f"Assessment cannot complete from {self.status}"
            )
        self.score = score
        self.status = AssessmentRunStatus.COMPLETED
        self.updated_at = datetime.now(timezone.utc)

    def fail(self) -> None:
        if self.status != AssessmentRunStatus.RUNNING:
            raise InvalidStateTransitionError(f"Assessment cannot fail from {self.status}")
        self.status = AssessmentRunStatus.FAILED
        self.updated_at = datetime.now(timezone.utc)


_GAP_STATUS_TRANSITIONS: dict[GapStatus, tuple[GapStatus, ...]] = {
    GapStatus.OPEN: (GapStatus.IN_PROGRESS, GapStatus.ACCEPTED, GapStatus.RESOLVED),
    GapStatus.IN_PROGRESS: (GapStatus.RESOLVED, GapStatus.ACCEPTED, GapStatus.OPEN),
    GapStatus.RESOLVED: (GapStatus.OPEN,),  # regression reopens
    GapStatus.ACCEPTED: (GapStatus.OPEN,),
}


@dataclass(slots=True)
class ComplianceGap:
    """A missing Control/Policy found by an assessment (docs §11)."""

    id: uuid.UUID
    assessment_id: uuid.UUID
    article_id: uuid.UUID
    severity: Severity
    description: str
    status: GapStatus
    created_at: datetime
    updated_at: datetime

    @classmethod
    def create(
        cls, assessment_id: uuid.UUID, article_id: uuid.UUID, severity: Severity, description: str,
    ) -> "ComplianceGap":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(), assessment_id=assessment_id, article_id=article_id,
            severity=severity, description=description, status=GapStatus.OPEN,
            created_at=now, updated_at=now,
        )

    def transition_to(self, target: GapStatus) -> None:
        allowed = _GAP_STATUS_TRANSITIONS.get(self.status, ())
        if target not in allowed:
            raise InvalidStateTransitionError(
                f"Gap cannot transition from {self.status} to {target}"
            )
        self.status = target
        self.updated_at = datetime.now(timezone.utc)


# -- Evidence --------------------------------------------------------------


@dataclass(slots=True)
class ComplianceEvidence:
    """Proof of compliance (docs §12). Immutable after submission — no
    update method; only soft-delete is provided (CLAUDE.md DB rules /
    docs §29 'Evidence Deleted' audit event)."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    assessment_id: uuid.UUID | None
    evidence_type: EvidenceType
    title: str
    description: str | None
    file_name: str | None
    content_type: str | None
    size_bytes: int | None
    storage_path: str | None
    created_at: datetime
    created_by: uuid.UUID | None
    deleted_at: datetime | None = None
    deleted_by: uuid.UUID | None = None

    @classmethod
    def create(
        cls,
        workspace_id: uuid.UUID,
        title: str,
        evidence_type: EvidenceType,
        *,
        assessment_id: uuid.UUID | None = None,
        description: str | None = None,
        file_name: str | None = None,
        content_type: str | None = None,
        size_bytes: int | None = None,
        storage_path: str | None = None,
        created_by: uuid.UUID | None = None,
    ) -> "ComplianceEvidence":
        return cls(
            id=uuid.uuid4(), workspace_id=workspace_id, assessment_id=assessment_id,
            evidence_type=evidence_type, title=title, description=description,
            file_name=file_name, content_type=content_type, size_bytes=size_bytes,
            storage_path=storage_path, created_at=datetime.now(timezone.utc),
            created_by=created_by,
        )

    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def soft_delete(self, actor_id: uuid.UUID) -> None:
        self.deleted_at = datetime.now(timezone.utc)
        self.deleted_by = actor_id
