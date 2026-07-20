import uuid
from typing import Any

from domain.entities.audit_log import AuditLog
from domain.entities.workspace import Workspace
from domain.exceptions.errors import DuplicateEntityError, EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.workspace_repository import WorkspaceRepository


class WorkspaceService:
    """Workspace ("Organization" in the product docs) settings management.
    Cross-workspace access never goes through here - callers always operate
    on their own workspace id taken from the authenticated user."""

    def __init__(
        self,
        workspace_repository: WorkspaceRepository,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._workspaces = workspace_repository
        self._audit_logs = audit_log_repository

    async def get_workspace(self, workspace_id: uuid.UUID) -> Workspace:
        workspace = await self._workspaces.get_by_id(workspace_id)
        if workspace is None:
            raise EntityNotFoundError("Workspace", str(workspace_id))
        return workspace

    async def update_workspace(
        self,
        workspace_id: uuid.UUID,
        actor_id: uuid.UUID,
        *,
        name: str | None = None,
        description: str | None = None,
        settings: dict[str, Any] | None = None,
    ) -> Workspace:
        workspace = await self.get_workspace(workspace_id)
        changes: dict[str, Any] = {}
        if name is not None and name != workspace.name:
            existing = await self._workspaces.get_by_name(name)
            if existing is not None and existing.id != workspace.id:
                raise DuplicateEntityError("Workspace", "name", name)
            workspace.name = name
            changes["name"] = name
        if description is not None:
            workspace.description = description
            changes["description"] = description
        if settings is not None:
            workspace.settings = settings
            changes["settings"] = "updated"
        if changes:
            await self._workspaces.update(workspace)
            await self._audit_logs.add(
                AuditLog.record(
                    actor_id, "Workspace", workspace.id, "WORKSPACE_UPDATED", changes
                )
            )
        return workspace
