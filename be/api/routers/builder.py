import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.builder import (
    CanvasPayload,
    ExecutionGraphResponse,
    GraphPreviewResponse,
    ValidationResultResponse,
)
from api.schemas.common import ApiResponse
from application.services.builder_service import BuilderService
from domain.entities.user import User
from domain.exceptions.errors import (
    EntityNotFoundError,
    GraphParseError,
    GraphValidationError,
    InvalidStateTransitionError,
)
from domain.services.graph_parser import serialize_graph
from domain.value_objects.permissions import Permissions
from infrastructure.repositories.mongo_builder_repository import MongoBuilderRepository
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_policy_repository import PostgresPolicyRepository
from infrastructure.repositories.postgres_policy_version_repository import (
    PostgresPolicyVersionRepository,
)

# Sub-resource of a specific PolicyVersion - same nesting as
# api/routers/policy_versions.py, kept separate because it is a distinct
# module (the Builder canvas lives in MongoDB, not PostgreSQL).
router = APIRouter(prefix="/policies", tags=["builder"])


def _build_builder_service(session: AsyncSession) -> BuilderService:
    return BuilderService(
        policy_repository=PostgresPolicyRepository(session),
        policy_version_repository=PostgresPolicyVersionRepository(session),
        builder_repository=MongoBuilderRepository(),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


def _path() -> str:
    return "/{policy_id}/versions/{version_id}/builder"


@router.get(_path(), response_model=ApiResponse[CanvasPayload])
async def get_canvas(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_READ))],
) -> ApiResponse[CanvasPayload]:
    """Canvas: the current React-Flow graph for this version. Returns an
    empty graph (not 404) when nothing has been saved yet."""
    service = _build_builder_service(session)
    try:
        graph = await service.get_canvas(current_user.workspace_id, policy_id, version_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=serialize_graph(graph))


@router.put(_path(), response_model=ApiResponse[CanvasPayload])
async def save_canvas(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    payload: CanvasPayload,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_EDIT))],
) -> ApiResponse[CanvasPayload]:
    """Canvas: full replace of nodes/edges/viewport, matching how React Flow
    hands over its whole canvas state on save. Only a Draft version's Builder
    is editable."""
    service = _build_builder_service(session)
    try:
        graph = await service.save_canvas(
            current_user.workspace_id, policy_id, version_id, current_user.id, payload
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except (GraphValidationError, GraphParseError) as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=serialize_graph(graph))


@router.post(_path() + "/validate", response_model=ApiResponse[ValidationResultResponse])
async def validate_canvas(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_VALIDATE))],
    payload: CanvasPayload | None = None,
) -> ApiResponse[ValidationResultResponse]:
    """Validation: dry run. Pass a candidate graph in the body to check it
    before saving, or omit the body to validate what is currently saved.
    Never persists anything and never raises on an invalid graph — the
    issues themselves ARE the response."""
    service = _build_builder_service(session)
    try:
        result = await service.validate_canvas(
            current_user.workspace_id, policy_id, version_id, payload
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except GraphParseError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return ApiResponse(data=ValidationResultResponse.from_result(result))


@router.get(_path() + "/preview", response_model=ApiResponse[GraphPreviewResponse])
async def preview_canvas(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_READ))],
) -> ApiResponse[GraphPreviewResponse]:
    """Preview: structured summary (trigger channels, conditions, actions,
    exceptions, complexity score) - not a live traffic simulation."""
    service = _build_builder_service(session)
    try:
        preview = await service.preview(current_user.workspace_id, policy_id, version_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=GraphPreviewResponse.from_preview(preview))


@router.get(_path() + "/execution-graph", response_model=ApiResponse[ExecutionGraphResponse])
async def get_execution_graph(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_READ))],
) -> ApiResponse[ExecutionGraphResponse]:
    """Execution Graph: topologically-ordered structure a future rule
    evaluation engine could walk. Requires the saved canvas to be
    structurally valid (acyclic, no dangling nodes)."""
    service = _build_builder_service(session)
    try:
        execution_graph = await service.execution_graph(
            current_user.workspace_id, policy_id, version_id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except GraphValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return ApiResponse(data=ExecutionGraphResponse.from_execution_graph(execution_graph))


@router.get(_path() + "/export", response_model=ApiResponse[CanvasPayload])
async def export_canvas(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_EXPORT))],
) -> ApiResponse[CanvasPayload]:
    """Export JSON: a portable snapshot of the canvas, importable into
    another policy version via /import."""
    service = _build_builder_service(session)
    try:
        exported = await service.export_json(current_user.workspace_id, policy_id, version_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=exported)


@router.post(_path() + "/import", response_model=ApiResponse[CanvasPayload])
async def import_canvas(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    payload: CanvasPayload,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_IMPORT))],
) -> ApiResponse[CanvasPayload]:
    """Import JSON: brings in a foreign graph (e.g. another policy's export)
    as this version's canvas. Same Draft-only + validation rules as save."""
    service = _build_builder_service(session)
    try:
        graph = await service.import_json(
            current_user.workspace_id, policy_id, version_id, current_user.id, payload
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except (GraphValidationError, GraphParseError) as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=serialize_graph(graph))


@router.post(_path() + "/submit", response_model=ApiResponse[CanvasPayload])
async def submit_builder(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.BUILDER_PUBLISH))],
) -> ApiResponse[CanvasPayload]:
    """'Submit Builder changes' (docs/07-security/02-rbac.md §9): validates
    the saved canvas and moves the version Draft -> Review."""
    service = _build_builder_service(session)
    try:
        graph = await service.submit(current_user.workspace_id, policy_id, version_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except GraphValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=serialize_graph(graph))
