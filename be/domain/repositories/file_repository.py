import uuid
from abc import ABC, abstractmethod

from domain.entities.file import FileAsset
from domain.value_objects.file import FileCategory


class FileRepository(ABC):
    @abstractmethod
    async def get_by_id(self, file_id: uuid.UUID) -> FileAsset | None: ...

    @abstractmethod
    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        category: FileCategory | None = None,
        keyword: str | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[FileAsset], int]: ...

    @abstractmethod
    async def add(self, file: FileAsset) -> None: ...

    @abstractmethod
    async def update(self, file: FileAsset) -> None: ...
