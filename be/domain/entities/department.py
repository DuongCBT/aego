import uuid
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(slots=True)
class Department:
    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    @classmethod
    def create(
        cls, workspace_id: uuid.UUID, name: str, description: str | None = None
    ) -> "Department":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            name=name,
            description=description,
            created_at=now,
            updated_at=now,
        )

    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        self.deleted_at = datetime.now(timezone.utc)
