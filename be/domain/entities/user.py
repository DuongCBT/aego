import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

from domain.value_objects.enums import UserStatus


@dataclass(slots=True)
class Permission:
    id: uuid.UUID
    code: str
    description: str | None = None


@dataclass(slots=True)
class Role:
    id: uuid.UUID
    name: str
    description: str | None = None
    permissions: list[Permission] = field(default_factory=list)

    def has_permission(self, code: str) -> bool:
        return any(permission.code == code for permission in self.permissions)


@dataclass(slots=True)
class User:
    id: uuid.UUID
    workspace_id: uuid.UUID
    username: str
    email: str
    full_name: str
    password_hash: str
    status: UserStatus
    created_at: datetime
    updated_at: datetime
    roles: list[Role] = field(default_factory=list)
    last_login: datetime | None = None
    department_id: uuid.UUID | None = None
    deleted_at: datetime | None = None

    @classmethod
    def create(
        cls,
        workspace_id: uuid.UUID,
        username: str,
        email: str,
        full_name: str,
        password_hash: str,
        department_id: uuid.UUID | None = None,
    ) -> "User":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            username=username,
            email=email,
            full_name=full_name,
            password_hash=password_hash,
            status=UserStatus.ACTIVE,
            created_at=now,
            updated_at=now,
            department_id=department_id,
        )

    def is_active(self) -> bool:
        return self.status == UserStatus.ACTIVE and self.deleted_at is None

    def disable(self) -> None:
        self.status = UserStatus.DISABLED
        self.updated_at = datetime.now(timezone.utc)

    def enable(self) -> None:
        self.status = UserStatus.ACTIVE
        self.updated_at = datetime.now(timezone.utc)

    def soft_delete(self) -> None:
        """Deleted users remain referenced in historical records (BR-USER-005);
        the row survives, queries exclude it."""
        self.deleted_at = datetime.now(timezone.utc)
        self.status = UserStatus.DISABLED

    def has_permission(self, code: str) -> bool:
        return any(role.has_permission(code) for role in self.roles)

    def permission_codes(self) -> set[str]:
        return {permission.code for role in self.roles for permission in role.permissions}

    def role_names(self) -> list[str]:
        return [role.name for role in self.roles]

    def record_login(self) -> None:
        self.last_login = datetime.now(timezone.utc)
