import uuid
from abc import ABC, abstractmethod

from domain.entities.user import Permission, Role


class RoleRepository(ABC):
    @abstractmethod
    async def get_by_id(self, role_id: uuid.UUID) -> Role | None: ...

    @abstractmethod
    async def get_by_name(self, name: str) -> Role | None: ...

    @abstractmethod
    async def list_all(self) -> list[Role]: ...


class PermissionRepository(ABC):
    @abstractmethod
    async def list_all(self) -> list[Permission]: ...
