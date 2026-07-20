from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiResponse
from api.schemas.role import PermissionResponse, RoleResponse
from domain.entities.user import User
from domain.value_objects.permissions import Permissions
from infrastructure.repositories.postgres_role_repository import (
    PostgresPermissionRepository,
    PostgresRoleRepository,
)

router = APIRouter(tags=["rbac"])


@router.get("/roles", response_model=ApiResponse[list[RoleResponse]])
async def list_roles(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_READ))],
) -> ApiResponse[list[RoleResponse]]:
    """Role catalog with effective permissions - needed by the role-assignment
    UI, hence gated by user.read rather than system.role.manage."""
    roles = await PostgresRoleRepository(session).list_all()
    return ApiResponse(data=[RoleResponse.from_role(role) for role in roles])


@router.get("/permissions", response_model=ApiResponse[list[PermissionResponse]])
async def list_permissions(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_READ))],
) -> ApiResponse[list[PermissionResponse]]:
    permissions = await PostgresPermissionRepository(session).list_all()
    return ApiResponse(data=[PermissionResponse.from_permission(p) for p in permissions])
