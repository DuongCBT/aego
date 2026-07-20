import asyncio
import uuid
from pathlib import Path, PurePosixPath

from domain.repositories.file_storage import FileStorage, StoredFile


class LocalFileStorage(FileStorage):
    """Filesystem-backed FileStorage (v1). Each file is written under
    `<base_dir>/<workspace_id>/<uuid><ext>` — the original file name is never
    used as a path component, which rules out path traversal via a crafted
    upload name (e.g. '../../etc/passwd')."""

    def __init__(self, base_dir: str) -> None:
        self._base_dir = Path(base_dir)

    async def save(self, *, workspace_id: str, file_name: str, content: bytes) -> StoredFile:
        return await asyncio.to_thread(self._save_sync, workspace_id, file_name, content)

    def _save_sync(self, workspace_id: str, file_name: str, content: bytes) -> StoredFile:
        extension = PurePosixPath(file_name).suffix[:16]  # bounded, defends against absurd input
        workspace_dir = self._base_dir / workspace_id
        workspace_dir.mkdir(parents=True, exist_ok=True)

        stored_name = f"{uuid.uuid4()}{extension}"
        destination = workspace_dir / stored_name
        destination.write_bytes(content)

        return StoredFile(storage_path=str(destination), size_bytes=len(content))

    async def load(self, storage_path: str) -> bytes:
        return await asyncio.to_thread(Path(storage_path).read_bytes)

    async def delete(self, storage_path: str) -> None:
        await asyncio.to_thread(self._delete_sync, storage_path)

    def _delete_sync(self, storage_path: str) -> None:
        path = Path(storage_path)
        if path.is_relative_to(self._base_dir):
            path.unlink(missing_ok=True)
