from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiResponse
from api.schemas.workspace import UpdateWorkspaceRequest, WorkspaceResponse
from application.services.workspace_service import WorkspaceService
from domain.entities.user import User
from domain.exceptions.errors import DuplicateEntityError
from domain.value_objects.permissions import Permissions
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_workspace_repository import (
    PostgresWorkspaceRepository,
)

router = APIRouter(prefix="/workspaces", tags=["workspace"])


def _build_workspace_service(session: AsyncSession) -> WorkspaceService:
    return WorkspaceService(
        workspace_repository=PostgresWorkspaceRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


@router.get("/current", response_model=ApiResponse[WorkspaceResponse])
async def get_current_workspace(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.ORGANIZATION_READ))],
) -> ApiResponse[WorkspaceResponse]:
    """Always the caller's own workspace - cross-workspace reads do not exist
    (docs/07-security/02-rbac.md §19)."""
    service = _build_workspace_service(session)
    workspace = await service.get_workspace(current_user.workspace_id)
    return ApiResponse(data=WorkspaceResponse.model_validate(workspace))


@router.patch("/current", response_model=ApiResponse[WorkspaceResponse])
async def update_current_workspace(
    payload: UpdateWorkspaceRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.ORGANIZATION_UPDATE))],
) -> ApiResponse[WorkspaceResponse]:
    service = _build_workspace_service(session)
    try:
        workspace = await service.update_workspace(
            current_user.workspace_id,
            current_user.id,
            name=payload.name,
            description=payload.description,
            settings=payload.settings,
        )
    except DuplicateEntityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=WorkspaceResponse.model_validate(workspace))
