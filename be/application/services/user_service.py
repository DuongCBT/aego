import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.user import User
from domain.exceptions.errors import (
    BusinessRuleViolationError,
    DuplicateEntityError,
    EntityNotFoundError,
)
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.department_repository import DepartmentRepository
from domain.repositories.refresh_token_store import RefreshTokenStore
from domain.repositories.role_repository import RoleRepository
from domain.repositories.user_repository import UserRepository
from domain.value_objects.enums import UserStatus
from infrastructure.security.password_hasher import hash_password

UNSET = object()


class UserService:
    """User CRUD + role assignment. Permissions are never assigned directly
    to users - only through roles (docs/07-security/02-rbac.md §3)."""

    def __init__(
        self,
        user_repository: UserRepository,
        audit_log_repository: AuditLogRepository,
        role_repository: RoleRepository,
        department_repository: DepartmentRepository,
        refresh_token_store: RefreshTokenStore,
    ) -> None:
        self._users = user_repository
        self._audit_logs = audit_log_repository
        self._roles = role_repository
        self._departments = department_repository
        self._refresh_tokens = refresh_token_store

    async def create_user(
        self,
        *,
        workspace_id: uuid.UUID,
        username: str,
        email: str,
        full_name: str,
        password: str,
        created_by: uuid.UUID,
        department_id: uuid.UUID | None = None,
        role_ids: list[uuid.UUID] | None = None,
    ) -> User:
        if await self._users.get_by_email(email) is not None:
            raise DuplicateEntityError("User", "email", email)
        if await self._users.get_by_username(workspace_id, username) is not None:
            raise DuplicateEntityError("User", "username", username)
        if department_id is not None:
            await self._require_department(workspace_id, department_id)

        user = User.create(
            workspace_id, username, email, full_name, hash_password(password), department_id
        )
        await self._users.add(user)

        role_names: list[str] = []
        for role_id in role_ids or []:
            role = await self._require_role(role_id)
            await self._users.assign_role(user.id, role.id, created_by)
            role_names.append(role.name)

        await self._audit_logs.add(
            AuditLog.record(
                created_by, "User", user.id, "USER_CREATED",
                {"email": email, "roles": role_names},
            )
        )
        return user

    async def get_user(self, workspace_id: uuid.UUID, user_id: uuid.UUID) -> User:
        user = await self._users.get_by_id(user_id)
        if user is None or user.workspace_id != workspace_id:
            raise EntityNotFoundError("User", str(user_id))
        return user

    async def list_users(
        self,
        workspace_id: uuid.UUID,
        *,
        search: str | None = None,
        status: UserStatus | None = None,
        department_id: uuid.UUID | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[User], int]:
        return await self._users.list_by_workspace(
            workspace_id,
            search=search,
            status=status,
            department_id=department_id,
            page=page,
            size=size,
        )

    async def update_user(
        self,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        actor_id: uuid.UUID,
        *,
        full_name: str | None = None,
        department_id: uuid.UUID | None | object = UNSET,
    ) -> User:
        user = await self.get_user(workspace_id, user_id)
        changes: dict[str, str | None] = {}
        if full_name is not None:
            user.full_name = full_name
            changes["full_name"] = full_name
        if department_id is not UNSET:
            if department_id is not None:
                await self._require_department(workspace_id, department_id)  # type: ignore[arg-type]
            user.department_id = department_id  # type: ignore[assignment]
            changes["department_id"] = str(department_id) if department_id else None
        if changes:
            await self._users.update(user)
            await self._audit_logs.add(
                AuditLog.record(actor_id, "User", user.id, "USER_UPDATED", changes)
            )
        return user

    async def disable_user(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, actor_id: uuid.UUID
    ) -> User:
        if user_id == actor_id:
            raise BusinessRuleViolationError("You cannot disable your own account")
        user = await self.get_user(workspace_id, user_id)
        user.disable()
        await self._users.update(user)
        # A disabled user must not keep valid sessions.
        await self._refresh_tokens.revoke_all_for_user(user.id)
        await self._audit_logs.add(
            AuditLog.record(actor_id, "User", user.id, "USER_DISABLED")
        )
        return user

    async def enable_user(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, actor_id: uuid.UUID
    ) -> User:
        user = await self.get_user(workspace_id, user_id)
        user.enable()
        await self._users.update(user)
        await self._audit_logs.add(AuditLog.record(actor_id, "User", user.id, "USER_ENABLED"))
        return user

    async def delete_user(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, actor_id: uuid.UUID
    ) -> None:
        if user_id == actor_id:
            raise BusinessRuleViolationError("You cannot delete your own account")
        user = await self.get_user(workspace_id, user_id)
        user.soft_delete()
        await self._users.update(user)
        await self._refresh_tokens.revoke_all_for_user(user.id)
        await self._audit_logs.add(AuditLog.record(actor_id, "User", user.id, "USER_DELETED"))

    async def assign_role(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, role_id: uuid.UUID, actor_id: uuid.UUID
    ) -> User:
        user = await self.get_user(workspace_id, user_id)
        role = await self._require_role(role_id)
        await self._users.assign_role(user.id, role.id, actor_id)
        await self._audit_logs.add(
            AuditLog.record(actor_id, "User", user.id, "ROLE_ASSIGNED", {"role": role.name})
        )
        return await self.get_user(workspace_id, user_id)

    async def remove_role(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, role_id: uuid.UUID, actor_id: uuid.UUID
    ) -> User:
        user = await self.get_user(workspace_id, user_id)
        role = await self._require_role(role_id)
        await self._users.remove_role(user.id, role.id)
        await self._audit_logs.add(
            AuditLog.record(actor_id, "User", user.id, "ROLE_REMOVED", {"role": role.name})
        )
        return await self.get_user(workspace_id, user_id)

    async def _require_role(self, role_id: uuid.UUID):
        role = await self._roles.get_by_id(role_id)
        if role is None:
            raise EntityNotFoundError("Role", str(role_id))
        return role

    async def _require_department(self, workspace_id: uuid.UUID, department_id: uuid.UUID) -> None:
        department = await self._departments.get_by_id(workspace_id, department_id)
        if department is None:
            raise EntityNotFoundError("Department", str(department_id))
