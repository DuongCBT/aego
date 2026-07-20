import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.file import FileAsset, FileVersion
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError, PermissionDeniedError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.file_permission_repository import FilePermissionRepository
from domain.repositories.file_repository import FileRepository
from domain.repositories.file_storage import FileStorage
from domain.repositories.file_version_repository import FileVersionRepository
from domain.services.data_classification_registry import classify_resource
from domain.services.file_access import can_download


class FileDownloadService:
    """Download, gated by Permission: the file must be CLEAN (Virus Scan
    passed) and the requesting user must pass domain/services/
    file_access.can_download (owner, workspace-shared, or an explicit
    FilePermission grant)."""

    def __init__(
        self,
        file_repository: FileRepository,
        version_repository: FileVersionRepository,
        permission_repository: FilePermissionRepository,
        file_storage: FileStorage,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._files = file_repository
        self._versions = version_repository
        self._permissions = permission_repository
        self._storage = file_storage
        self._audit_logs = audit_log_repository

    async def download(
        self,
        workspace_id: uuid.UUID,
        file_id: uuid.UUID,
        user_id: uuid.UUID,
        role_ids: set[uuid.UUID],
        actor_id: uuid.UUID,
    ) -> tuple[FileAsset, FileVersion, bytes]:
        file, version = await self._require_current_version(workspace_id, file_id)

        grants = await self._permissions.list_by_file(file_id)
        if not can_download(file, user_id=user_id, role_ids=role_ids, grants=grants):
            raise PermissionDeniedError("file.download")

        if not version.is_downloadable():
            raise BusinessRuleViolationError(
                f"File version is not downloadable (scan status: {version.scan_status.value})"
            )

        content = await self._storage.load(version.storage_path)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "FileVersion", version.id, "FILE_DOWNLOADED",
                {
                    "versionNumber": version.version_number,
                    # docs/07-security/04-data-classification.md §28 monitors
                    # "Access to Restricted data" - carrying the classification
                    # on every download event is what makes that monitorable.
                    "classification": classify_resource("File").value,
                },
            )
        )
        return file, version, content

    async def _require_current_version(
        self, workspace_id: uuid.UUID, file_id: uuid.UUID
    ) -> tuple[FileAsset, FileVersion]:
        file = await self._files.get_by_id(file_id)
        if file is None or file.is_deleted() or file.workspace_id != workspace_id:
            raise EntityNotFoundError("File", str(file_id))
        if file.current_version_id is None:
            raise EntityNotFoundError("FileVersion", "current")
        version = await self._versions.get_by_id(file.current_version_id)
        if version is None:
            raise EntityNotFoundError("FileVersion", str(file.current_version_id))
        return file, version
