import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.department import Department
from domain.exceptions.errors import (
    BusinessRuleViolationError,
    DuplicateEntityError,
    EntityNotFoundError,
)
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.department_repository import DepartmentRepository


class DepartmentService:
    def __init__(
        self,
        department_repository: DepartmentRepository,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._departments = department_repository
        self._audit_logs = audit_log_repository

    async def create_department(
        self,
        workspace_id: uuid.UUID,
        actor_id: uuid.UUID,
        *,
        name: str,
        description: str | None = None,
    ) -> Department:
        if await self._departments.get_by_name(workspace_id, name) is not None:
            raise DuplicateEntityError("Department", "name", name)
        department = Department.create(workspace_id, name, description)
        await self._departments.add(department)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "Department", department.id, "DEPARTMENT_CREATED", {"name": name}
            )
        )
        return department

    async def get_department(
        self, workspace_id: uuid.UUID, department_id: uuid.UUID
    ) -> Department:
        department = await self._departments.get_by_id(workspace_id, department_id)
        if department is None:
            raise EntityNotFoundError("Department", str(department_id))
        return department

    async def list_departments(self, workspace_id: uuid.UUID) -> list[Department]:
        return await self._departments.list_by_workspace(workspace_id)

    async def update_department(
        self,
        workspace_id: uuid.UUID,
        department_id: uuid.UUID,
        actor_id: uuid.UUID,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Department:
        department = await self.get_department(workspace_id, department_id)
        if name is not None and name != department.name:
            if await self._departments.get_by_name(workspace_id, name) is not None:
                raise DuplicateEntityError("Department", "name", name)
            department.name = name
        if description is not None:
            department.description = description
        await self._departments.update(department)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "Department", department.id, "DEPARTMENT_UPDATED",
                {"name": department.name},
            )
        )
        return department

    async def delete_department(
        self, workspace_id: uuid.UUID, department_id: uuid.UUID, actor_id: uuid.UUID
    ) -> None:
        department = await self.get_department(workspace_id, department_id)
        user_count = await self._departments.count_users(department.id)
        if user_count > 0:
            raise BusinessRuleViolationError(
                f"Department still has {user_count} user(s); reassign them first"
            )
        department.soft_delete()
        await self._departments.update(department)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "Department", department.id, "DEPARTMENT_DELETED",
                {"name": department.name},
            )
        )
