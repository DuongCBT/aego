import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiResponse
from api.schemas.policy_version import PolicyVersionResponse
from application.services.policy_service import PolicyService
from domain.entities.user import User
from domain.exceptions.errors import (
    BusinessRuleViolationError,
    EntityNotFoundError,
    InvalidStateTransitionError,
)
from domain.value_objects.permissions import Permissions
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_policy_repository import PostgresPolicyRepository
from infrastructure.repositories.postgres_policy_version_repository import (
    PostgresPolicyVersionRepository,
)

# Same /policies prefix as api/routers/policies.py by design: versions are a
# sub-resource of Policy, not an independently addressable root
# (docs/03-domain/01-domain-model.md forbids external references to
# PolicyVersion), kept in a separate file for readability only.
router = APIRouter(prefix="/policies", tags=["policy-versions"])


def _build_policy_service(session: AsyncSession) -> PolicyService:
    return PolicyService(
        policy_repository=PostgresPolicyRepository(session),
        policy_version_repository=PostgresPolicyVersionRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


@router.get(
    "/{policy_id}/versions", response_model=ApiResponse[list[PolicyVersionResponse]]
)
async def list_versions(
    policy_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.VERSION_READ))],
) -> ApiResponse[list[PolicyVersionResponse]]:
    """History: every immutable snapshot of this policy, newest first."""
    service = _build_policy_service(session)
    try:
        versions = await service.list_versions(current_user.workspace_id, policy_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=[PolicyVersionResponse.model_validate(v) for v in versions])


@router.get(
    "/{policy_id}/versions/{version_id}", response_model=ApiResponse[PolicyVersionResponse]
)
async def get_version(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.VERSION_READ))],
) -> ApiResponse[PolicyVersionResponse]:
    service = _build_policy_service(session)
    try:
        version = await service.get_version(current_user.workspace_id, policy_id, version_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=PolicyVersionResponse.model_validate(version))


@router.post(
    "/{policy_id}/versions/{version_id}/submit",
    response_model=ApiResponse[PolicyVersionResponse],
)
async def submit_version(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.APPROVAL_SUBMIT))],
) -> ApiResponse[PolicyVersionResponse]:
    """Draft -> Review. Independent of Policy.status (see PolicyService
    docstring): a later version can be submitted while the policy is Active."""
    service = _build_policy_service(session)
    try:
        version = await service.submit_version(
            current_user.workspace_id, policy_id, version_id, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=PolicyVersionResponse.model_validate(version))


@router.post(
    "/{policy_id}/versions/{version_id}/approve",
    response_model=ApiResponse[PolicyVersionResponse],
)
async def approve_version(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.APPROVAL_APPROVE))],
) -> ApiResponse[PolicyVersionResponse]:
    """Review -> Approved. A version must reach Approved before it can be
    published (see /publish)."""
    service = _build_policy_service(session)
    try:
        version = await service.approve_version(
            current_user.workspace_id, policy_id, version_id, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=PolicyVersionResponse.model_validate(version))


@router.post(
    "/{policy_id}/versions/{version_id}/reject",
    response_model=ApiResponse[PolicyVersionResponse],
)
async def reject_version(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.APPROVAL_REJECT))],
) -> ApiResponse[PolicyVersionResponse]:
    """Review -> Draft."""
    service = _build_policy_service(session)
    try:
        version = await service.reject_version(
            current_user.workspace_id, policy_id, version_id, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=PolicyVersionResponse.model_validate(version))


@router.post(
    "/{policy_id}/versions/{version_id}/publish",
    response_model=ApiResponse[PolicyVersionResponse],
)
async def publish_version(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.VERSION_PUBLISH))],
) -> ApiResponse[PolicyVersionResponse]:
    service = _build_policy_service(session)
    try:
        version = await service.publish_version(
            current_user.workspace_id, policy_id, version_id, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=PolicyVersionResponse.model_validate(version))


@router.post(
    "/{policy_id}/versions/{version_id}/restore",
    response_model=ApiResponse[PolicyVersionResponse],
    status_code=status.HTTP_201_CREATED,
)
async def restore_version(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.VERSION_RESTORE))],
) -> ApiResponse[PolicyVersionResponse]:
    """Rollback: clones `version_id`'s content into a brand new Draft version.
    The source version is left untouched (history is immutable)."""
    service = _build_policy_service(session)
    try:
        restored = await service.restore_version(
            current_user.workspace_id, policy_id, version_id, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except BusinessRuleViolationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=PolicyVersionResponse.model_validate(restored))
