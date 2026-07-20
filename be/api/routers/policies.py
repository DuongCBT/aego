import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiErrorResponse, ApiResponse
from api.schemas.policy import CreatePolicyRequest, PolicyListResponse, PolicyResponse
from application.services.policy_service import PolicyService
from domain.entities.user import User
from domain.exceptions.errors import DuplicateEntityError, EntityNotFoundError, InvalidStateTransitionError
from domain.value_objects.enums import PolicyStatus
from domain.value_objects.permissions import Permissions
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_policy_repository import PostgresPolicyRepository
from infrastructure.repositories.postgres_policy_version_repository import (
    PostgresPolicyVersionRepository,
)

router = APIRouter(prefix="/policies", tags=["policies"])


def _build_policy_service(session: AsyncSession) -> PolicyService:
    return PolicyService(
        policy_repository=PostgresPolicyRepository(session),
        policy_version_repository=PostgresPolicyVersionRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


@router.post(
    "",
    response_model=ApiResponse[PolicyResponse],
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {"model": ApiErrorResponse, "description": "A policy with this name already exists in the workspace."},
        422: {"model": ApiErrorResponse, "description": "Request validation failed."},
    },
)
async def create_policy(
    payload: CreatePolicyRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.POLICY_CREATE))],
) -> ApiResponse[PolicyResponse]:
    service = _build_policy_service(session)
    try:
        policy = await service.create_policy(
            workspace_id=current_user.workspace_id,
            name=payload.name,
            description=payload.description,
            severity=payload.severity,
            owner_id=current_user.id,
        )
    except DuplicateEntityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=PolicyResponse.model_validate(policy))


@router.get("", response_model=ApiResponse[PolicyListResponse])
async def list_policies(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.POLICY_READ))],
    status_filter: Annotated[PolicyStatus | None, Query(alias="status")] = None,
    search: str | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[PolicyListResponse]:
    service = _build_policy_service(session)
    items, total = await service.list_policies(
        current_user.workspace_id, status=status_filter, search=search, page=page, size=size
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=PolicyListResponse(
            items=[PolicyResponse.model_validate(item) for item in items],
            page=page,
            size=size,
            total_elements=total,
            total_pages=total_pages,
        )
    )


@router.get("/{policy_id}", response_model=ApiResponse[PolicyResponse])
async def get_policy(
    policy_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.POLICY_READ))],
) -> ApiResponse[PolicyResponse]:
    service = _build_policy_service(session)
    try:
        policy = await service.get_policy(current_user.workspace_id, policy_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=PolicyResponse.model_validate(policy))


@router.delete("/{policy_id}", response_model=ApiResponse[dict])
async def delete_policy(
    policy_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.POLICY_DELETE))],
) -> ApiResponse[dict]:
    service = _build_policy_service(session)
    try:
        await service.delete_policy(current_user.workspace_id, policy_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data={"id": str(policy_id), "deleted": True})


@router.post(
    "/{policy_id}/clone", response_model=ApiResponse[PolicyResponse], status_code=status.HTTP_201_CREATED
)
async def clone_policy(
    policy_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.POLICY_CREATE))],
) -> ApiResponse[PolicyResponse]:
    """Creates a new Policy from this one's metadata as a fresh Draft
    (docs/06-api/03-policy-api.md: version history is not copied)."""
    service = _build_policy_service(session)
    try:
        clone = await service.clone_policy(current_user.workspace_id, policy_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=PolicyResponse.model_validate(clone))


def _lifecycle_endpoint(
    *,
    action_name: str,
    permission: str,
    service_method_name: str,
):
    """Builds one POST /{policy_id}/{action} handler. All seven lifecycle
    actions share the same shape (load -> transition -> persist -> audit),
    so the endpoint body is generated once instead of duplicated seven times.
    """

    async def _handler(
        policy_id: uuid.UUID,
        session: Annotated[AsyncSession, Depends(get_session)],
        current_user: Annotated[User, Depends(require_permission(permission))],
    ) -> ApiResponse[PolicyResponse]:
        service = _build_policy_service(session)
        method = getattr(service, service_method_name)
        try:
            policy = await method(current_user.workspace_id, policy_id, current_user.id)
        except EntityNotFoundError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
        except InvalidStateTransitionError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        await session.commit()
        return ApiResponse(data=PolicyResponse.model_validate(policy))

    _handler.__name__ = action_name
    return _handler


router.add_api_route(
    "/{policy_id}/submit",
    _lifecycle_endpoint(
        action_name="submit_policy",
        permission=Permissions.APPROVAL_SUBMIT,
        service_method_name="submit_for_review",
    ),
    methods=["POST"],
    response_model=ApiResponse[PolicyResponse],
)
router.add_api_route(
    "/{policy_id}/approve",
    _lifecycle_endpoint(
        action_name="approve_policy",
        permission=Permissions.APPROVAL_APPROVE,
        service_method_name="approve",
    ),
    methods=["POST"],
    response_model=ApiResponse[PolicyResponse],
)
router.add_api_route(
    "/{policy_id}/reject",
    _lifecycle_endpoint(
        action_name="reject_policy",
        permission=Permissions.APPROVAL_REJECT,
        service_method_name="reject",
    ),
    methods=["POST"],
    response_model=ApiResponse[PolicyResponse],
)
router.add_api_route(
    "/{policy_id}/activate",
    _lifecycle_endpoint(
        action_name="activate_policy",
        permission=Permissions.POLICY_ACTIVATE,
        service_method_name="activate",
    ),
    methods=["POST"],
    response_model=ApiResponse[PolicyResponse],
)
router.add_api_route(
    "/{policy_id}/suspend",
    _lifecycle_endpoint(
        # Not an explicit permission in docs/07-security/02-rbac.md; treated
        # as an operational update to an Active policy.
        action_name="suspend_policy",
        permission=Permissions.POLICY_UPDATE,
        service_method_name="suspend",
    ),
    methods=["POST"],
    response_model=ApiResponse[PolicyResponse],
)
router.add_api_route(
    "/{policy_id}/resume",
    _lifecycle_endpoint(
        action_name="resume_policy",
        permission=Permissions.POLICY_UPDATE,
        service_method_name="resume",
    ),
    methods=["POST"],
    response_model=ApiResponse[PolicyResponse],
)
router.add_api_route(
    "/{policy_id}/archive",
    _lifecycle_endpoint(
        action_name="archive_policy",
        permission=Permissions.POLICY_ARCHIVE,
        service_method_name="archive",
    ),
    methods=["POST"],
    response_model=ApiResponse[PolicyResponse],
)
