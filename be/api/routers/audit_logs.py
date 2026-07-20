import json
import uuid
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.audit_log import (
    AuditLogListResponse,
    AuditLogResponse,
    RetentionCategoryResult,
    RetentionPolicyEntry,
    RetentionPolicyResponse,
    RetentionPurgeResponse,
)
from api.schemas.common import ApiErrorResponse, ApiResponse
from application.services.audit_log_service import AuditLogService
from application.services.audit_retention_service import AuditRetentionService
from config.settings import get_settings
from domain.entities.user import User
from domain.services.audit_retention_policy import RETENTION_DAYS_BY_EVENT_TYPE
from domain.value_objects.audit import AuditEventType, AuditStatus
from domain.value_objects.permissions import Permissions
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.storage.local_file_storage import LocalFileStorage

router = APIRouter(prefix="/audit-logs", tags=["audit"])


@router.get(
    "",
    response_model=ApiResponse[AuditLogListResponse],
    responses={403: {"model": ApiErrorResponse, "description": "Missing audit.read permission."}},
)
async def list_audit_logs(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AUDIT_READ))],
    entity_type: str | None = None,
    event_type: AuditEventType | None = None,
    status_filter: Annotated[AuditStatus | None, Query(alias="status")] = None,
    user_id: uuid.UUID | None = None,
    correlation_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[AuditLogListResponse]:
    service = AuditLogService(PostgresAuditLogRepository(session))
    items, total = await service.list_audit_logs(
        current_user.workspace_id, entity_type=entity_type, event_type=event_type,
        status=status_filter, user_id=user_id, correlation_id=correlation_id,
        date_from=date_from, date_to=date_to, page=page, size=size,
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=AuditLogListResponse(
            items=[AuditLogResponse.model_validate(item) for item in items],
            page=page,
            size=size,
            total_elements=total,
            total_pages=total_pages,
        )
    )


@router.get("/user-activity", response_model=ApiResponse[AuditLogListResponse])
async def list_user_activity(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AUDIT_READ))],
    status_filter: Annotated[AuditStatus | None, Query(alias="status")] = None,
    user_id: uuid.UUID | None = None,
    correlation_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[AuditLogListResponse]:
    """Authentication + Authorization events (login/logout, session, and
    permission-denial activity)."""
    service = AuditLogService(PostgresAuditLogRepository(session))
    items, total = await service.get_user_activity(
        current_user.workspace_id, status=status_filter, user_id=user_id, correlation_id=correlation_id,
        date_from=date_from, date_to=date_to, page=page, size=size,
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=AuditLogListResponse(
            items=[AuditLogResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get("/policy-activity", response_model=ApiResponse[AuditLogListResponse])
async def list_policy_activity(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AUDIT_READ))],
    entity_type: str | None = None,
    status_filter: Annotated[AuditStatus | None, Query(alias="status")] = None,
    user_id: uuid.UUID | None = None,
    correlation_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[AuditLogListResponse]:
    """Policy + Version + Builder events (the full policy lifecycle).
    `entity_type` narrows further, e.g. 'Policy' only."""
    service = AuditLogService(PostgresAuditLogRepository(session))
    items, total = await service.get_policy_activity(
        current_user.workspace_id, entity_type=entity_type, status=status_filter, user_id=user_id,
        correlation_id=correlation_id, date_from=date_from, date_to=date_to, page=page, size=size,
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=AuditLogListResponse(
            items=[AuditLogResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get("/ai-activity", response_model=ApiResponse[AuditLogListResponse])
async def list_ai_activity(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AUDIT_READ))],
    status_filter: Annotated[AuditStatus | None, Query(alias="status")] = None,
    user_id: uuid.UUID | None = None,
    correlation_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[AuditLogListResponse]:
    """AI chat/generation/RAG events."""
    service = AuditLogService(PostgresAuditLogRepository(session))
    items, total = await service.get_ai_activity(
        current_user.workspace_id, status=status_filter, user_id=user_id, correlation_id=correlation_id,
        date_from=date_from, date_to=date_to, page=page, size=size,
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=AuditLogListResponse(
            items=[AuditLogResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get(
    "/export",
    responses={
        200: {
            "description": "A JSON array of audit log entries (same shape as AuditLogResponse), "
            "returned as a downloadable attachment rather than the {success, data, timestamp} "
            "envelope every other endpoint uses - export is a file, not a paginated list view.",
            "content": {"application/json": {"schema": {"type": "array", "items": {"type": "object"}}}},
        }
    },
)
async def export_audit_logs(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AUDIT_EXPORT))],
    entity_type: str | None = None,
    event_type: AuditEventType | None = None,
    status_filter: Annotated[AuditStatus | None, Query(alias="status")] = None,
    user_id: uuid.UUID | None = None,
    correlation_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> Response:
    """JSON export (docs §25 'exportable for audit purposes', §27 JSON
    format), capped at `audit_export_max_rows` per request. Downloadable as
    an attachment rather than returned inline through ApiResponse — export
    is a file, not a paginated list view."""
    settings = get_settings()
    service = AuditLogService(PostgresAuditLogRepository(session))
    items = await service.export_audit_logs(
        current_user.workspace_id, entity_type=entity_type, event_type=event_type, status=status_filter,
        user_id=user_id, correlation_id=correlation_id, date_from=date_from, date_to=date_to,
        max_rows=settings.audit_export_max_rows,
    )
    payload = json.dumps(
        [AuditLogResponse.model_validate(item).model_dump(mode="json") for item in items], indent=2
    )
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    return Response(
        content=payload,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="audit-log-export-{stamp}.json"'},
    )


@router.get("/retention/policy", response_model=ApiResponse[RetentionPolicyResponse])
async def get_retention_policy(
    current_user: Annotated[User, Depends(require_permission(Permissions.AUDIT_READ))],
) -> ApiResponse[RetentionPolicyResponse]:
    """Read-only reference endpoint exposing the configured retention
    policy (docs §22) — a static code-level registry, same simplification
    already made for Data Classification (domain/services/
    data_classification_registry.py) rather than a DB-configurable table."""
    entries = [
        RetentionPolicyEntry(event_type=event_type, retention_days=days, permanent=days is None)
        for event_type, days in RETENTION_DAYS_BY_EVENT_TYPE.items()
    ]
    return ApiResponse(data=RetentionPolicyResponse(entries=entries))


@router.post("/retention/purge", response_model=ApiResponse[RetentionPurgeResponse])
async def purge_expired_audit_logs(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.AUDIT_MANAGE))],
) -> ApiResponse[RetentionPurgeResponse]:
    """Archives (JSON, docs §22/§23 reconciliation) then purges every
    entry past its category's retention cutoff, across all workspaces —
    retention is an operational/compliance sweep, not a per-tenant view.
    Not run automatically: meant to be triggered by an external cron / k8s
    CronJob, same pattern as Notification's process_due_retries endpoint,
    since no in-process scheduler exists in this codebase."""
    settings = get_settings()
    service = AuditRetentionService(
        PostgresAuditLogRepository(session), LocalFileStorage(settings.audit_archive_dir)
    )
    results = await service.archive_and_purge_expired(current_user.id)
    await session.commit()

    categories = [
        RetentionCategoryResult(
            event_type=event_type, archived_count=result["archived_count"], archive_paths=result["archive_paths"]
        )
        for event_type, result in results.items()
    ]
    total_archived = sum(result["archived_count"] for result in results.values())
    return ApiResponse(data=RetentionPurgeResponse(categories=categories, total_archived=total_archived))
