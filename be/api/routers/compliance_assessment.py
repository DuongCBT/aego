import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiErrorResponse, ApiResponse
from api.schemas.compliance import (
    ComplianceAssessmentListResponse,
    ComplianceAssessmentResponse,
    ComplianceAssessmentResultResponse,
    ComplianceCoverageResponse,
    ComplianceScoreResponse,
    CoverageEntryResponse,
    GapAnalysisRequest,
    GapAnalysisResponse,
    MappingTraceEntryResponse,
    PerformAssessmentRequest,
    PolicyComplianceMappingResponse,
    PolicyTraceabilityResponse,
    RecordMappingRequest,
    UpdateGapStatusRequest,
)
from application.services.compliance_assessment_service import ComplianceAssessmentService
from application.services.compliance_mapping_service import ComplianceMappingService
from domain.entities.user import User
from domain.exceptions.errors import EntityNotFoundError, InvalidStateTransitionError
from domain.value_objects.permissions import Permissions
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_compliance_assessment_repository import (
    PostgresComplianceAssessmentRepository,
)
from infrastructure.repositories.postgres_compliance_gap_repository import (
    PostgresComplianceGapRepository,
)
from infrastructure.repositories.postgres_compliance_reference_repository import (
    PostgresComplianceArticleRepository,
    PostgresComplianceControlRepository,
    PostgresComplianceFrameworkRepository,
)
from infrastructure.repositories.postgres_policy_compliance_repository import (
    PostgresPolicyComplianceRepository,
)
from infrastructure.repositories.postgres_policy_repository import PostgresPolicyRepository
from infrastructure.repositories.postgres_policy_version_repository import (
    PostgresPolicyVersionRepository,
)

router = APIRouter(prefix="/compliance", tags=["compliance"])


def _build_assessment_service(session: AsyncSession) -> ComplianceAssessmentService:
    return ComplianceAssessmentService(
        assessment_repository=PostgresComplianceAssessmentRepository(session),
        gap_repository=PostgresComplianceGapRepository(session),
        mapping_repository=PostgresPolicyComplianceRepository(session),
        framework_repository=PostgresComplianceFrameworkRepository(session),
        article_repository=PostgresComplianceArticleRepository(session),
        control_repository=PostgresComplianceControlRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


def _build_mapping_service(session: AsyncSession) -> ComplianceMappingService:
    return ComplianceMappingService(
        mapping_repository=PostgresPolicyComplianceRepository(session),
        article_repository=PostgresComplianceArticleRepository(session),
        framework_repository=PostgresComplianceFrameworkRepository(session),
        policy_repository=PostgresPolicyRepository(session),
        policy_version_repository=PostgresPolicyVersionRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


# -- Mapping / Traceability -----------------------------------------------


@router.post(
    "/policies/{policy_id}/versions/{version_id}/mapping",
    response_model=ApiResponse[PolicyComplianceMappingResponse],
    status_code=status.HTTP_201_CREATED,
)
async def record_mapping(
    policy_id: uuid.UUID,
    version_id: uuid.UUID,
    payload: RecordMappingRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_ASSESSMENT_CREATE))],
) -> ApiResponse[PolicyComplianceMappingResponse]:
    service = _build_mapping_service(session)
    try:
        mapping = await service.record_mapping(
            current_user.workspace_id, policy_id, version_id, payload.article_id,
            payload.status, current_user.id,
            confidence=payload.confidence, recommendation=payload.recommendation,
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(
        data=PolicyComplianceMappingResponse(
            id=mapping.id, policy_version_id=mapping.policy_version_id,
            compliance_article_id=mapping.compliance_article_id, status=mapping.status,
            confidence=mapping.confidence, recommendation=mapping.recommendation,
            created_at=mapping.created_at,
        )
    )


@router.get("/policies/{policy_id}/mapping", response_model=ApiResponse[PolicyTraceabilityResponse])
async def get_policy_mapping(
    policy_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
) -> ApiResponse[PolicyTraceabilityResponse]:
    service = _build_mapping_service(session)
    try:
        entries = await service.get_policy_traceability(current_user.workspace_id, policy_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(
        data=PolicyTraceabilityResponse(
            items=[MappingTraceEntryResponse.from_entry(e) for e in entries]
        )
    )


# -- Assessment ---------------------------------------------------------


@router.post(
    "/assessments",
    response_model=ApiResponse[ComplianceAssessmentResultResponse],
    status_code=status.HTTP_201_CREATED,
    responses={
        404: {"model": ApiErrorResponse, "description": "Framework not found."},
        422: {"model": ApiErrorResponse, "description": "Request validation failed."},
    },
)
async def perform_assessment(
    payload: PerformAssessmentRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_ASSESSMENT_CREATE))],
) -> ApiResponse[ComplianceAssessmentResultResponse]:
    service = _build_assessment_service(session)
    try:
        assessment, _score, gaps = await service.perform_assessment(
            current_user.workspace_id, payload.framework_id, current_user.id, payload.assessment_type
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=ComplianceAssessmentResultResponse.from_entities(assessment, gaps))


@router.get("/assessments", response_model=ApiResponse[ComplianceAssessmentListResponse])
async def list_assessments(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_ASSESSMENT_READ))],
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[ComplianceAssessmentListResponse]:
    service = _build_assessment_service(session)
    items, total = await service.list_assessments(current_user.workspace_id, page=page, size=size)
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=ComplianceAssessmentListResponse(
            items=[ComplianceAssessmentResponse.from_entity(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get(
    "/assessments/{assessment_id}", response_model=ApiResponse[ComplianceAssessmentResultResponse]
)
async def get_assessment(
    assessment_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_ASSESSMENT_READ))],
) -> ApiResponse[ComplianceAssessmentResultResponse]:
    service = _build_assessment_service(session)
    try:
        assessment, gaps = await service.get_assessment(current_user.workspace_id, assessment_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=ComplianceAssessmentResultResponse.from_entities(assessment, gaps))


# -- Gap lifecycle -----------------------------------------------------


@router.post("/gaps/{gap_id}/status", response_model=ApiResponse[dict])
async def update_gap_status(
    gap_id: uuid.UUID,
    payload: UpdateGapStatusRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_GAP_ANALYZE))],
) -> ApiResponse[dict]:
    service = _build_assessment_service(session)
    try:
        gap = await service.update_gap_status(
            current_user.workspace_id, gap_id, payload.status, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidStateTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data={"id": str(gap.id), "status": gap.status.value})


# -- Gap Analysis ---------------------------------------------------------


@router.post("/gap-analysis", response_model=ApiResponse[GapAnalysisResponse])
async def run_gap_analysis(
    payload: GapAnalysisRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_GAP_ANALYZE))],
) -> ApiResponse[GapAnalysisResponse]:
    service = _build_assessment_service(session)
    try:
        assessment, entries = await service.analyze_gaps_for_workspace(
            current_user.workspace_id, payload.framework_id, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=GapAnalysisResponse.from_entries(assessment.id, entries))


# -- Compliance Score / Coverage -----------------------------------------


@router.get("/score", response_model=ApiResponse[ComplianceScoreResponse])
async def get_compliance_score(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
    framework_id: uuid.UUID | None = None,
) -> ApiResponse[ComplianceScoreResponse]:
    service = _build_assessment_service(session)
    result = await service.compliance_score(current_user.workspace_id, framework_id)
    return ApiResponse(data=ComplianceScoreResponse.from_result(result))


@router.get("/coverage", response_model=ApiResponse[ComplianceCoverageResponse])
async def get_compliance_coverage(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
    framework_id: uuid.UUID | None = None,
) -> ApiResponse[ComplianceCoverageResponse]:
    service = _build_assessment_service(session)
    entries = await service.policy_coverage(current_user.workspace_id, framework_id)
    return ApiResponse(
        data=ComplianceCoverageResponse(items=[CoverageEntryResponse.from_entry(e) for e in entries])
    )
