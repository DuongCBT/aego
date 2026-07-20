import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiResponse
from api.schemas.department import (
    CreateDepartmentRequest,
    DepartmentResponse,
    UpdateDepartmentRequest,
)
from application.services.department_service import DepartmentService
from domain.entities.user import User
from domain.exceptions.errors import DuplicateEntityError
from domain.value_objects.permissions import Permissions
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_department_repository import (
    PostgresDepartmentRepository,
)

router = APIRouter(prefix="/departments", tags=["departments"])


def _build_department_service(session: AsyncSession) -> DepartmentService:
    return DepartmentService(
        department_repository=PostgresDepartmentRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


@router.post(
    "", response_model=ApiResponse[DepartmentResponse], status_code=status.HTTP_201_CREATED
)
async def create_department(
    payload: CreateDepartmentRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.ORGANIZATION_SETTINGS))],
) -> ApiResponse[DepartmentResponse]:
    service = _build_department_service(session)
    try:
        department = await service.create_department(
            current_user.workspace_id,
            current_user.id,
            name=payload.name,
            description=payload.description,
        )
    except DuplicateEntityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=DepartmentResponse.model_validate(department))


@router.get("", response_model=ApiResponse[list[DepartmentResponse]])
async def list_departments(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_READ))],
) -> ApiResponse[list[DepartmentResponse]]:
    service = _build_department_service(session)
    departments = await service.list_departments(current_user.workspace_id)
    return ApiResponse(data=[DepartmentResponse.model_validate(d) for d in departments])


@router.get("/{department_id}", response_model=ApiResponse[DepartmentResponse])
async def get_department(
    department_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_READ))],
) -> ApiResponse[DepartmentResponse]:
    service = _build_department_service(session)
    department = await service.get_department(current_user.workspace_id, department_id)
    return ApiResponse(data=DepartmentResponse.model_validate(department))


@router.patch("/{department_id}", response_model=ApiResponse[DepartmentResponse])
async def update_department(
    department_id: uuid.UUID,
    payload: UpdateDepartmentRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.ORGANIZATION_SETTINGS))],
) -> ApiResponse[DepartmentResponse]:
    service = _build_department_service(session)
    try:
        department = await service.update_department(
            current_user.workspace_id,
            department_id,
            current_user.id,
            name=payload.name,
            description=payload.description,
        )
    except DuplicateEntityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=DepartmentResponse.model_validate(department))


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_department(
    department_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.ORGANIZATION_SETTINGS))],
) -> None:
    service = _build_department_service(session)
    await service.delete_department(current_user.workspace_id, department_id, current_user.id)
    await session.commit()
