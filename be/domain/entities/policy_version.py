import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from domain.exceptions.errors import InvalidStateTransitionError
from domain.value_objects.enums import PolicyVersionStatus


@dataclass(slots=True)
class PolicyVersion:
    """Immutable snapshot metadata. Actual content (rules/graph/AI output) is
    stored in MongoDB and referenced here by document id — never inline."""

    id: uuid.UUID
    policy_id: uuid.UUID
    version_number: int
    status: PolicyVersionStatus
    created_by: uuid.UUID
    created_at: datetime
    builder_document_id: str | None = None
    policy_document_id: str | None = None
    ai_document_id: str | None = None
    published_at: datetime | None = None

    @classmethod
    def create_draft(
        cls, policy_id: uuid.UUID, version_number: int, created_by: uuid.UUID
    ) -> "PolicyVersion":
        return cls(
            id=uuid.uuid4(),
            policy_id=policy_id,
            version_number=version_number,
            status=PolicyVersionStatus.DRAFT,
            created_by=created_by,
            created_at=datetime.now(timezone.utc),
        )

    @classmethod
    def restore_from(
        cls, source: "PolicyVersion", version_number: int, created_by: uuid.UUID
    ) -> "PolicyVersion":
        """Rollback: 'Restoring Version X does NOT reactivate it; instead it's
        cloned into a new version' (docs/03-domain/02-policy-lifecycle.md).
        The new Draft starts pointing at the same content-document references
        as the source; a future Builder edit is what forks a new document."""
        draft = cls.create_draft(source.policy_id, version_number, created_by)
        draft.builder_document_id = source.builder_document_id
        draft.policy_document_id = source.policy_document_id
        draft.ai_document_id = source.ai_document_id
        return draft

    def is_editable(self) -> bool:
        return self.status == PolicyVersionStatus.DRAFT

    def submit_for_review(self) -> None:
        if self.status != PolicyVersionStatus.DRAFT:
            raise InvalidStateTransitionError("Only a Draft version can be submitted for review")
        self.status = PolicyVersionStatus.REVIEW

    def approve(self) -> None:
        if self.status != PolicyVersionStatus.REVIEW:
            raise InvalidStateTransitionError("Only a version In Review can be approved")
        self.status = PolicyVersionStatus.APPROVED

    def reject(self) -> None:
        if self.status != PolicyVersionStatus.REVIEW:
            raise InvalidStateTransitionError("Only a version In Review can be rejected")
        self.status = PolicyVersionStatus.DRAFT

    def publish(self) -> None:
        if self.status != PolicyVersionStatus.APPROVED:
            raise InvalidStateTransitionError("Only an Approved version can be published")
        self.status = PolicyVersionStatus.PUBLISHED
        self.published_at = datetime.now(timezone.utc)

    def archive(self) -> None:
        self.status = PolicyVersionStatus.ARCHIVED
