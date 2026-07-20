import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiResponse
from api.schemas.compliance import (
    ApplyTemplateRequest,
    ApplyTemplateResponse,
    ComplianceControlListResponse,
    ComplianceControlResponse,
    ComplianceFrameworkListResponse,
    ComplianceFrameworkResponse,
    ComplianceRequirementDetailResponse,
    ComplianceRequirementResponse,
    ComplianceTemplateDetailResponse,
    ComplianceTemplateListResponse,
    ComplianceTemplateResponse,
    ComplianceTemplateRuleResponse,
)
from application.services.compliance_catalog_service import ComplianceCatalogService
from application.services.compliance_template_service import ComplianceTemplateService
from application.services.policy_service import PolicyService
from domain.entities.user import User
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.value_objects.permissions import Permissions
from infrastructure.repositories.mongo_builder_repository import MongoBuilderRepository
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_compliance_reference_repository import (
    PostgresComplianceArticleRepository,
    PostgresComplianceControlRepository,
    PostgresComplianceFrameworkRepository,
)
from infrastructure.repositories.postgres_compliance_template_repository import (
    PostgresComplianceTemplateRepository,
)
from infrastructure.repositories.postgres_policy_repository import PostgresPolicyRepository
from infrastructure.repositories.postgres_policy_version_repository import (
    PostgresPolicyVersionRepository,
)

router = APIRouter(prefix="/compliance", tags=["compliance"])


def _build_catalog_service(session: AsyncSession) -> ComplianceCatalogService:
    return ComplianceCatalogService(
        framework_repository=PostgresComplianceFrameworkRepository(session),
        article_repository=PostgresComplianceArticleRepository(session),
        control_repository=PostgresComplianceControlRepository(session),
    )


def _build_template_service(session: AsyncSession) -> ComplianceTemplateService:
    policy_service = PolicyService(
        policy_repository=PostgresPolicyRepository(session),
        policy_version_repository=PostgresPolicyVersionRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )
    return ComplianceTemplateService(
        template_repository=PostgresComplianceTemplateRepository(session),
        builder_repository=MongoBuilderRepository(),
        policy_version_repository=PostgresPolicyVersionRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
        policy_service=policy_service,
    )


# -- Regulation (Framework) ------------------------------------------------


@router.get("/regulations", response_model=ApiResponse[ComplianceFrameworkListResponse])
async def list_regulations(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
    country: str | None = None,
    keyword: str | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[ComplianceFrameworkListResponse]:
    service = _build_catalog_service(session)
    items, total = await service.list_frameworks(country=country, keyword=keyword, page=page, size=size)
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=ComplianceFrameworkListResponse(
            items=[ComplianceFrameworkResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get("/regulations/{regulation_id}", response_model=ApiResponse[ComplianceFrameworkResponse])
async def get_regulation(
    regulation_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
) -> ApiResponse[ComplianceFrameworkResponse]:
    service = _build_catalog_service(session)
    try:
        framework = await service.get_framework(regulation_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=ComplianceFrameworkResponse.model_validate(framework))


@router.get(
    "/regulations/{regulation_id}/requirements",
    response_model=ApiResponse[list[ComplianceRequirementResponse]],
)
async def list_requirements(
    regulation_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
) -> ApiResponse[list[ComplianceRequirementResponse]]:
    service = _build_catalog_service(session)
    try:
        articles = await service.list_requirements(regulation_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=[ComplianceRequirementResponse.model_validate(a) for a in articles])


@router.get(
    "/requirements/{requirement_id}", response_model=ApiResponse[ComplianceRequirementDetailResponse]
)
async def get_requirement(
    requirement_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
) -> ApiResponse[ComplianceRequirementDetailResponse]:
    service = _build_catalog_service(session)
    try:
        article, controls = await service.get_requirement_with_controls(requirement_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(
        data=ComplianceRequirementDetailResponse(
            requirement=ComplianceRequirementResponse.model_validate(article),
            recommended_controls=[ComplianceControlResponse.model_validate(c) for c in controls],
        )
    )


# -- Control ---------------------------------------------------------------


@router.get("/controls", response_model=ApiResponse[ComplianceControlListResponse])
async def list_controls(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
    category: str | None = None,
    severity: str | None = None,
    keyword: str | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[ComplianceControlListResponse]:
    service = _build_catalog_service(session)
    items, total = await service.list_controls(
        category=category, severity=severity, keyword=keyword, page=page, size=size
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=ComplianceControlListResponse(
            items=[ComplianceControlResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get("/controls/{control_id}", response_model=ApiResponse[ComplianceControlResponse])
async def get_control(
    control_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
) -> ApiResponse[ComplianceControlResponse]:
    service = _build_catalog_service(session)
    try:
        control = await service.get_control(control_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=ComplianceControlResponse.model_validate(control))


# -- Template ---------------------------------------------------------------


@router.get("/templates", response_model=ApiResponse[ComplianceTemplateListResponse])
async def list_templates(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
    industry: str | None = None,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    keyword: str | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[ComplianceTemplateListResponse]:
    service = _build_template_service(session)
    items, total = await service.list_templates(
        industry=industry, status=status_filter, keyword=keyword, page=page, size=size
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=ComplianceTemplateListResponse(
            items=[ComplianceTemplateResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get("/templates/{template_id}", response_model=ApiResponse[ComplianceTemplateDetailResponse])
async def get_template(
    template_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
) -> ApiResponse[ComplianceTemplateDetailResponse]:
    service = _build_template_service(session)
    try:
        template, rules, covered_ids = await service.get_template_detail(template_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(
        data=ComplianceTemplateDetailResponse(
            template=ComplianceTemplateResponse.model_validate(template),
            rules=[ComplianceTemplateRuleResponse.model_validate(r) for r in rules],
            covered_requirement_ids=covered_ids,
        )
    )


@router.post(
    "/templates/{template_id}/apply",
    response_model=ApiResponse[ApplyTemplateResponse],
    status_code=status.HTTP_201_CREATED,
)
async def apply_template(
    template_id: uuid.UUID,
    payload: ApplyTemplateRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_TEMPLATE_APPLY))],
) -> ApiResponse[ApplyTemplateResponse]:
    service = _build_template_service(session)
    try:
        policy, graph = await service.apply_template(
            current_user.workspace_id, template_id, payload.policy_name, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except BusinessRuleViolationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(
        data=ApplyTemplateResponse(policyId=policy.id, versionId=graph.policy_version_id)
    )
