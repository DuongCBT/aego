import uuid
from abc import ABC, abstractmethod

from domain.entities.user import User
from domain.value_objects.enums import UserStatus


class UserRepository(ABC):
    """Soft-deleted users are excluded from every lookup; they persist only as
    historical references by id in other tables (BR-USER-005)."""

    @abstractmethod
    async def get_by_id(self, user_id: uuid.UUID) -> User | None: ...

    @abstractmethod
    async def get_by_username(self, workspace_id: uuid.UUID, username: str) -> User | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    async def add(self, user: User) -> None: ...

    @abstractmethod
    async def update(self, user: User) -> None: ...

    @abstractmethod
    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        search: str | None = None,
        status: UserStatus | None = None,
        department_id: uuid.UUID | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[User], int]: ...

    @abstractmethod
    async def assign_role(
        self, user_id: uuid.UUID, role_id: uuid.UUID, assigned_by: uuid.UUID
    ) -> None: ...

    @abstractmethod
    async def remove_role(self, user_id: uuid.UUID, role_id: uuid.UUID) -> None: ...
