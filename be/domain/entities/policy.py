import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from domain.exceptions.errors import InvalidStateTransitionError
from domain.value_objects.enums import POLICY_STATUS_TRANSITIONS, PolicyStatus, Severity


@dataclass(slots=True)
class Policy:
    """Aggregate root. Holds only metadata — rule/graph content lives in MongoDB
    (policy_documents / builder_documents), referenced from PolicyVersion."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    description: str | None
    severity: Severity
    status: PolicyStatus
    current_version: int
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    @classmethod
    def create(
        cls,
        workspace_id: uuid.UUID,
        name: str,
        description: str | None,
        severity: Severity,
        owner_id: uuid.UUID,
    ) -> "Policy":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            name=name,
            description=description,
            severity=severity,
            status=PolicyStatus.DRAFT,
            current_version=1,
            owner_id=owner_id,
            created_at=now,
            updated_at=now,
        )

    def transition_to(self, target: PolicyStatus) -> None:
        allowed = POLICY_STATUS_TRANSITIONS.get(self.status, ())
        if target not in allowed:
            raise InvalidStateTransitionError(
                f"Policy cannot transition from {self.status} to {target}"
            )
        self.status = target
        self.updated_at = datetime.now(timezone.utc)

    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        if self.status != PolicyStatus.DRAFT:
            raise InvalidStateTransitionError("Only a Draft policy may be deleted")
        self.deleted_at = datetime.now(timezone.utc)
