import uuid
from typing import Any

from domain.entities.audit_log import AuditLog
from domain.entities.file import FileAsset, FileVersion
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.file_repository import FileRepository
from domain.repositories.file_storage import FileStorage
from domain.repositories.file_version_repository import FileVersionRepository
from domain.services.file_checksum import compute_sha256
from domain.value_objects.file import FileCategory


class FileUploadService:
    """Upload + Version (docs/07-security/01-security-model.md §17: type
    validated, size validated, stored securely). Virus Scan and OCR are a
    separate concern owned by FileProcessingService, run as a background
    task after this returns - mirrors the RAG module's ingestion/indexing
    split."""

    def __init__(
        self,
        file_repository: FileRepository,
        version_repository: FileVersionRepository,
        file_storage: FileStorage,
        audit_log_repository: AuditLogRepository,
        *,
        max_size_bytes: int,
        blocked_extensions: frozenset[str],
    ) -> None:
        self._files = file_repository
        self._versions = version_repository
        self._storage = file_storage
        self._audit_logs = audit_log_repository
        self._max_size_bytes = max_size_bytes
        self._blocked_extensions = blocked_extensions

    async def upload_file(
        self,
        *,
        workspace_id: uuid.UUID,
        file_name: str,
        category: FileCategory,
        actor_id: uuid.UUID,
        content: bytes,
        content_type: str | None,
        is_shared: bool = True,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> tuple[FileAsset, FileVersion]:
        self._validate(file_name, content)

        file = FileAsset.create(
            workspace_id, file_name, category, is_shared=is_shared, tags=tags, metadata=metadata,
            created_by=actor_id,
        )
        await self._files.add(file)

        version = await self._store_version(
            workspace_id, file.id, 1, file_name, content, content_type, actor_id
        )
        file.set_current_version(version.id, actor_id)
        await self._files.update(file)

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "File", file.id, "FILE_UPLOADED",
                {"fileName": file_name, "sizeBytes": len(content), "category": category.value},
            )
        )
        return file, version

    async def upload_new_version(
        self,
        workspace_id: uuid.UUID,
        file_id: uuid.UUID,
        actor_id: uuid.UUID,
        *,
        content: bytes,
        content_type: str | None,
        file_name: str | None = None,
    ) -> tuple[FileAsset, FileVersion]:
        file = await self._require_file(workspace_id, file_id)
        effective_name = file_name or file.file_name
        self._validate(effective_name, content)

        existing = await self._versions.list_by_file(file_id)
        next_number = (existing[0].version_number + 1) if existing else 1

        version = await self._store_version(
            workspace_id, file_id, next_number, effective_name, content, content_type, actor_id
        )
        file.set_current_version(version.id, actor_id)
        await self._files.update(file)

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "File", file.id, "FILE_VERSION_UPLOADED",
                {"versionNumber": next_number, "sizeBytes": len(content)},
            )
        )
        return file, version

    async def update_metadata(
        self,
        workspace_id: uuid.UUID,
        file_id: uuid.UUID,
        actor_id: uuid.UUID,
        *,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> FileAsset:
        file = await self._require_file(workspace_id, file_id)
        file.update_metadata(tags=tags, metadata=metadata, actor_id=actor_id)
        await self._files.update(file)
        return file

    async def delete_file(self, workspace_id: uuid.UUID, file_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        file = await self._require_file(workspace_id, file_id)
        file.soft_delete(actor_id)
        await self._files.update(file)
        await self._audit_logs.add(AuditLog.record(actor_id, "File", file.id, "FILE_DELETED", {}))

    async def get_file(self, workspace_id: uuid.UUID, file_id: uuid.UUID) -> FileAsset:
        return await self._require_file(workspace_id, file_id)

    async def list_versions(self, workspace_id: uuid.UUID, file_id: uuid.UUID) -> list[FileVersion]:
        await self._require_file(workspace_id, file_id)
        return await self._versions.list_by_file(file_id)

    def _validate(self, file_name: str, content: bytes) -> None:
        if len(content) > self._max_size_bytes:
            raise BusinessRuleViolationError(f"File exceeds the {self._max_size_bytes} byte limit")
        extension = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
        if extension in self._blocked_extensions:
            raise BusinessRuleViolationError(
                f"File type '.{extension}' is not permitted "
                "(docs/07-security/01-security-model.md §17: executables are rejected)"
            )

    async def _store_version(
        self, workspace_id: uuid.UUID, file_id: uuid.UUID, version_number: int, file_name: str,
        content: bytes, content_type: str | None, actor_id: uuid.UUID,
    ) -> FileVersion:
        stored = await self._storage.save(
            workspace_id=str(workspace_id), file_name=file_name, content=content
        )
        version = FileVersion.create(
            file_id, version_number, stored.storage_path, file_name, content_type,
            stored.size_bytes, compute_sha256(content), actor_id,
        )
        await self._versions.add(version)
        return version

    async def _require_file(self, workspace_id: uuid.UUID, file_id: uuid.UUID) -> FileAsset:
        file = await self._files.get_by_id(file_id)
        if file is None or file.is_deleted() or file.workspace_id != workspace_id:
            raise EntityNotFoundError("File", str(file_id))
        return file
