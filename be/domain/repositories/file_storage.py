from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class StoredFile:
    storage_path: str
    size_bytes: int


class FileStorage(ABC):
    """Port for persisting uploaded binary content (Evidence attachments).
    Swappable: infrastructure/storage/local_file_storage.py is the v1
    implementation; an S3-backed adapter can implement this same port
    without touching the application layer."""

    @abstractmethod
    async def save(self, *, workspace_id: str, file_name: str, content: bytes) -> StoredFile: ...

    @abstractmethod
    async def load(self, storage_path: str) -> bytes: ...

    @abstractmethod
    async def delete(self, storage_path: str) -> None: ...
