import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiResponse
from api.schemas.user import (
    AssignRoleRequest,
    CreateUserRequest,
    UpdateUserRequest,
    UserListResponse,
    UserResponse,
)
from application.services.user_service import UNSET, UserService
from domain.entities.user import User
from domain.exceptions.errors import DuplicateEntityError, EntityNotFoundError
from domain.value_objects.enums import UserStatus
from domain.value_objects.permissions import Permissions
from infrastructure.cache.redis_client import get_redis
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_department_repository import (
    PostgresDepartmentRepository,
)
from infrastructure.repositories.postgres_role_repository import PostgresRoleRepository
from infrastructure.repositories.postgres_user_repository import PostgresUserRepository
from infrastructure.security.redis_refresh_token_store import RedisRefreshTokenStore

router = APIRouter(prefix="/users", tags=["users"])


def _build_user_service(session: AsyncSession) -> UserService:
    return UserService(
        user_repository=PostgresUserRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
        role_repository=PostgresRoleRepository(session),
        department_repository=PostgresDepartmentRepository(session),
        refresh_token_store=RedisRefreshTokenStore(get_redis()),
    )


@router.post("", response_model=ApiResponse[UserResponse], status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: CreateUserRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_CREATE))],
) -> ApiResponse[UserResponse]:
    service = _build_user_service(session)
    try:
        user = await service.create_user(
            workspace_id=current_user.workspace_id,
            username=payload.username,
            email=payload.email,
            full_name=payload.full_name,
            password=payload.password,
            created_by=current_user.id,
            department_id=payload.department_id,
            role_ids=payload.role_ids,
        )
    except DuplicateEntityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=UserResponse.from_user(user))


@router.get("", response_model=ApiResponse[UserListResponse])
async def list_users(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_READ))],
    search: str | None = None,
    status_filter: Annotated[UserStatus | None, Query(alias="status")] = None,
    department_id: uuid.UUID | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[UserListResponse]:
    service = _build_user_service(session)
    items, total = await service.list_users(
        current_user.workspace_id,
        search=search,
        status=status_filter,
        department_id=department_id,
        page=page,
        size=size,
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=UserListResponse(
            items=[UserResponse.from_user(item) for item in items],
            page=page,
            size=size,
            total_elements=total,
            total_pages=total_pages,
        )
    )


@router.get("/{user_id}", response_model=ApiResponse[UserResponse])
async def get_user(
    user_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_READ))],
) -> ApiResponse[UserResponse]:
    service = _build_user_service(session)
    user = await service.get_user(current_user.workspace_id, user_id)
    return ApiResponse(data=UserResponse.from_user(user))


@router.patch("/{user_id}", response_model=ApiResponse[UserResponse])
async def update_user(
    user_id: uuid.UUID,
    payload: UpdateUserRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_UPDATE))],
) -> ApiResponse[UserResponse]:
    service = _build_user_service(session)
    user = await service.update_user(
        current_user.workspace_id,
        user_id,
        current_user.id,
        full_name=payload.full_name,
        # department_id: absent = keep, null = unassign, value = reassign
        department_id=(
            payload.department_id if "department_id" in payload.model_fields_set else UNSET
        ),
    )
    await session.commit()
    return ApiResponse(data=UserResponse.from_user(user))


@router.post("/{user_id}/disable", response_model=ApiResponse[UserResponse])
async def disable_user(
    user_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_DISABLE))],
) -> ApiResponse[UserResponse]:
    service = _build_user_service(session)
    user = await service.disable_user(current_user.workspace_id, user_id, current_user.id)
    await session.commit()
    return ApiResponse(data=UserResponse.from_user(user))


@router.post("/{user_id}/enable", response_model=ApiResponse[UserResponse])
async def enable_user(
    user_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_DISABLE))],
) -> ApiResponse[UserResponse]:
    service = _build_user_service(session)
    user = await service.enable_user(current_user.workspace_id, user_id, current_user.id)
    await session.commit()
    return ApiResponse(data=UserResponse.from_user(user))


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_DELETE))],
) -> None:
    service = _build_user_service(session)
    await service.delete_user(current_user.workspace_id, user_id, current_user.id)
    await session.commit()


@router.post("/{user_id}/roles", response_model=ApiResponse[UserResponse])
async def assign_role(
    user_id: uuid.UUID,
    payload: AssignRoleRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_UPDATE))],
) -> ApiResponse[UserResponse]:
    service = _build_user_service(session)
    user = await service.assign_role(
        current_user.workspace_id, user_id, payload.role_id, current_user.id
    )
    await session.commit()
    return ApiResponse(data=UserResponse.from_user(user))


@router.delete("/{user_id}/roles/{role_id}", response_model=ApiResponse[UserResponse])
async def remove_role(
    user_id: uuid.UUID,
    role_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_UPDATE))],
) -> ApiResponse[UserResponse]:
    service = _build_user_service(session)
    user = await service.remove_role(
        current_user.workspace_id, user_id, role_id, current_user.id
    )
    await session.commit()
    return ApiResponse(data=UserResponse.from_user(user))
