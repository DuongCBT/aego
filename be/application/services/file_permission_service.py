import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.file import FilePermissionGrant
from domain.exceptions.errors import EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.file_permission_repository import FilePermissionRepository
from domain.repositories.file_repository import FileRepository
from domain.value_objects.file import FileAccessLevel, FilePrincipalType


class FilePermissionService:
    """Manages the fine-grained ACL (Permission bullet) for files with
    is_shared=False. Gated at the API layer by the coarse file.share RBAC
    permission - this service just does the workspace-scoped CRUD."""

    def __init__(
        self,
        file_repository: FileRepository,
        permission_repository: FilePermissionRepository,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._files = file_repository
        self._permissions = permission_repository
        self._audit_logs = audit_log_repository

    async def grant(
        self,
        workspace_id: uuid.UUID,
        file_id: uuid.UUID,
        principal_type: FilePrincipalType,
        principal_id: uuid.UUID,
        access_level: FileAccessLevel,
        actor_id: uuid.UUID,
    ) -> FilePermissionGrant:
        await self._require_file(workspace_id, file_id)
        grant = FilePermissionGrant.grant(file_id, principal_type, principal_id, access_level, actor_id)
        await self._permissions.add(grant)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "File", file_id, "FILE_PERMISSION_GRANTED",
                {"principalType": principal_type.value, "principalId": str(principal_id),
                 "accessLevel": access_level.value},
            )
        )
        return grant

    async def revoke(
        self,
        workspace_id: uuid.UUID,
        file_id: uuid.UUID,
        principal_type: FilePrincipalType,
        principal_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> None:
        await self._require_file(workspace_id, file_id)
        await self._permissions.revoke(file_id, principal_type.value, principal_id)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "File", file_id, "FILE_PERMISSION_REVOKED",
                {"principalType": principal_type.value, "principalId": str(principal_id)},
            )
        )

    async def list_grants(self, workspace_id: uuid.UUID, file_id: uuid.UUID) -> list[FilePermissionGrant]:
        await self._require_file(workspace_id, file_id)
        return await self._permissions.list_by_file(file_id)

    async def _require_file(self, workspace_id: uuid.UUID, file_id: uuid.UUID) -> None:
        file = await self._files.get_by_id(file_id)
        if file is None or file.is_deleted() or file.workspace_id != workspace_id:
            raise EntityNotFoundError("File", str(file_id))
