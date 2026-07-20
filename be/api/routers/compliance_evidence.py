import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiResponse
from api.schemas.compliance import ComplianceEvidenceListResponse, ComplianceEvidenceResponse
from application.services.compliance_evidence_service import ComplianceEvidenceService
from config.settings import get_settings
from domain.entities.user import User
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.value_objects.compliance import EvidenceType
from domain.value_objects.permissions import Permissions
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_compliance_evidence_repository import (
    PostgresComplianceEvidenceRepository,
)
from infrastructure.storage.local_file_storage import LocalFileStorage

router = APIRouter(prefix="/compliance/evidence", tags=["compliance"])


def _build_evidence_service(session: AsyncSession) -> ComplianceEvidenceService:
    settings = get_settings()
    return ComplianceEvidenceService(
        evidence_repository=PostgresComplianceEvidenceRepository(session),
        file_storage=LocalFileStorage(settings.evidence_storage_dir),
        audit_log_repository=PostgresAuditLogRepository(session),
        max_size_bytes=settings.evidence_max_size_bytes,
    )


@router.get("", response_model=ApiResponse[ComplianceEvidenceListResponse])
async def list_evidence(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
    assessment_id: uuid.UUID | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[ComplianceEvidenceListResponse]:
    service = _build_evidence_service(session)
    items, total = await service.list_evidence(
        current_user.workspace_id, assessment_id=assessment_id, page=page, size=size
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=ComplianceEvidenceListResponse(
            items=[ComplianceEvidenceResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get("/{evidence_id}", response_model=ApiResponse[ComplianceEvidenceResponse])
async def get_evidence(
    evidence_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_READ))],
) -> ApiResponse[ComplianceEvidenceResponse]:
    service = _build_evidence_service(session)
    try:
        evidence = await service.get_evidence(current_user.workspace_id, evidence_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=ComplianceEvidenceResponse.model_validate(evidence))


@router.post("", response_model=ApiResponse[ComplianceEvidenceResponse], status_code=status.HTTP_201_CREATED)
async def upload_evidence(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_ASSESSMENT_CREATE))],
    title: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
    assessment_id: Annotated[uuid.UUID | None, Form()] = None,
    description: Annotated[str | None, Form()] = None,
) -> ApiResponse[ComplianceEvidenceResponse]:
    service = _build_evidence_service(session)
    content = await file.read()
    try:
        evidence = await service.upload_evidence(
            current_user.workspace_id, title, current_user.id,
            assessment_id=assessment_id, description=description,
            file_name=file.filename, content_type=file.content_type, content=content,
            evidence_type=EvidenceType.MANUAL,
        )
    except BusinessRuleViolationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=ComplianceEvidenceResponse.model_validate(evidence))


@router.delete("/{evidence_id}", response_model=ApiResponse[dict])
async def delete_evidence(
    evidence_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.COMPLIANCE_ASSESSMENT_CREATE))],
) -> ApiResponse[dict]:
    service = _build_evidence_service(session)
    try:
        await service.delete_evidence(current_user.workspace_id, evidence_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data={"id": str(evidence_id), "deleted": True})
