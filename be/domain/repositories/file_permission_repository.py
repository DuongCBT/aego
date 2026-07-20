import uuid
from abc import ABC, abstractmethod

from domain.entities.file import FilePermissionGrant


class FilePermissionRepository(ABC):
    @abstractmethod
    async def list_by_file(self, file_id: uuid.UUID) -> list[FilePermissionGrant]: ...

    @abstractmethod
    async def add(self, grant: FilePermissionGrant) -> None: ...

    @abstractmethod
    async def revoke(self, file_id: uuid.UUID, principal_type: str, principal_id: uuid.UUID) -> None: ...
