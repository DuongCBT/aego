import uuid
from abc import ABC, abstractmethod

from domain.entities.department import Department


class DepartmentRepository(ABC):
    @abstractmethod
    async def get_by_id(
        self, workspace_id: uuid.UUID, department_id: uuid.UUID
    ) -> Department | None: ...

    @abstractmethod
    async def get_by_name(self, workspace_id: uuid.UUID, name: str) -> Department | None: ...

    @abstractmethod
    async def list_by_workspace(self, workspace_id: uuid.UUID) -> list[Department]: ...

    @abstractmethod
    async def count_users(self, department_id: uuid.UUID) -> int:
        """Active (non-deleted) users assigned to the department."""

    @abstractmethod
    async def add(self, department: Department) -> None: ...

    @abstractmethod
    async def update(self, department: Department) -> None: ...
