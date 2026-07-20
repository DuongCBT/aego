import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from domain.value_objects.enums import WorkspaceStatus


@dataclass(slots=True)
class Workspace:
    id: uuid.UUID
    name: str
    description: str | None
    status: WorkspaceStatus
    created_at: datetime
    updated_at: datetime
    settings: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(cls, name: str, description: str | None = None) -> "Workspace":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(),
            name=name,
            description=description,
            status=WorkspaceStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )

    def is_active(self) -> bool:
        return self.status == WorkspaceStatus.ACTIVE

    def suspend(self) -> None:
        self.status = WorkspaceStatus.SUSPENDED
        self.updated_at = datetime.now(timezone.utc)
