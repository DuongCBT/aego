import uuid
from abc import ABC, abstractmethod

from domain.entities.file import FileVersion


class FileVersionRepository(ABC):
    @abstractmethod
    async def get_by_id(self, version_id: uuid.UUID) -> FileVersion | None: ...

    @abstractmethod
    async def list_by_file(self, file_id: uuid.UUID) -> list[FileVersion]:
        """Newest first."""

    @abstractmethod
    async def add(self, version: FileVersion) -> None: ...

    @abstractmethod
    async def update(self, version: FileVersion) -> None: ...
