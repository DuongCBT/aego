import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiErrorResponse, ApiResponse
from api.schemas.dashboard import (
    CreateWidgetRequest,
    DashboardSummaryResponse,
    DashboardWidgetListResponse,
    DashboardWidgetResponse,
    ReorderWidgetsRequest,
    UpdateWidgetRequest,
    WidgetDataResponse,
    WidgetWithDataResponse,
)
from application.services.audit_log_service import AuditLogService
from application.services.compliance_assessment_service import ComplianceAssessmentService
from application.services.dashboard_data_service import DashboardDataService
from application.services.dashboard_widget_service import DashboardWidgetService
from config.settings import get_settings
from domain.entities.user import User
from domain.exceptions.errors import EntityNotFoundError
from domain.value_objects.permissions import Permissions
from infrastructure.cache.redis_client import get_redis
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
from infrastructure.repositories.postgres_dashboard_widget_repository import (
    PostgresDashboardWidgetRepository,
)
from infrastructure.repositories.postgres_policy_compliance_repository import (
    PostgresPolicyComplianceRepository,
)
from infrastructure.repositories.postgres_policy_repository import PostgresPolicyRepository

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _build_widget_service(session: AsyncSession) -> DashboardWidgetService:
    return DashboardWidgetService(
        widget_repository=PostgresDashboardWidgetRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )


def _build_data_service(session: AsyncSession, redis: Redis) -> DashboardDataService:
    settings = get_settings()
    compliance_assessment_service = ComplianceAssessmentService(
        assessment_repository=PostgresComplianceAssessmentRepository(session),
        gap_repository=PostgresComplianceGapRepository(session),
        mapping_repository=PostgresPolicyComplianceRepository(session),
        framework_repository=PostgresComplianceFrameworkRepository(session),
        article_repository=PostgresComplianceArticleRepository(session),
        control_repository=PostgresComplianceControlRepository(session),
        audit_log_repository=PostgresAuditLogRepository(session),
    )
    return DashboardDataService(
        policy_repository=PostgresPolicyRepository(session),
        compliance_assessment_service=compliance_assessment_service,
        compliance_gap_repository=PostgresComplianceGapRepository(session),
        audit_log_service=AuditLogService(PostgresAuditLogRepository(session)),
        redis=redis,
        policy_stale_after_days=settings.dashboard_policy_stale_after_days,
        ai_usage_window_days=settings.dashboard_ai_usage_window_days,
        top_risk_limit=settings.dashboard_top_risk_limit,
        recent_activity_limit=settings.dashboard_recent_activity_limit,
        cache_ttl_seconds=settings.dashboard_cache_ttl_seconds,
    )


@router.get(
    "/summary",
    response_model=ApiResponse[DashboardSummaryResponse],
    responses={403: {"model": ApiErrorResponse, "description": "Missing dashboard.read permission."}},
)
async def get_dashboard_summary(
    session: Annotated[AsyncSession, Depends(get_session)],
    redis: Annotated[Redis, Depends(get_redis)],
    current_user: Annotated[User, Depends(require_permission(Permissions.DASHBOARD_READ))],
) -> ApiResponse[DashboardSummaryResponse]:
    """One-shot Executive Dashboard load: the current user's widget layout
    (auto-provisioned with defaults on first visit) plus each widget's live
    data, assembled together so the frontend can render the whole page from
    a single call."""
    widget_service = _build_widget_service(session)
    data_service = _build_data_service(session, redis)

    widgets = await widget_service.list_widgets(current_user.workspace_id, current_user.id)
    await session.commit()  # persists default-provisioned widgets, if any

    items = []
    for widget in widgets:
        data = await data_service.get_widget_data(current_user.workspace_id, widget.widget_type, config=widget.config)
        items.append(
            WidgetWithDataResponse(widget=DashboardWidgetResponse.model_validate(widget), data=data)
        )
    return ApiResponse(data=DashboardSummaryResponse(widgets=items))


@router.get("/widgets", response_model=ApiResponse[DashboardWidgetListResponse])
async def list_widgets(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.DASHBOARD_READ))],
) -> ApiResponse[DashboardWidgetListResponse]:
    service = _build_widget_service(session)
    widgets = await service.list_widgets(current_user.workspace_id, current_user.id)
    await session.commit()
    return ApiResponse(
        data=DashboardWidgetListResponse(items=[DashboardWidgetResponse.model_validate(w) for w in widgets])
    )


@router.get("/widgets/{widget_id}/data", response_model=ApiResponse[WidgetDataResponse])
async def get_widget_data(
    widget_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    redis: Annotated[Redis, Depends(get_redis)],
    current_user: Annotated[User, Depends(require_permission(Permissions.DASHBOARD_READ))],
) -> ApiResponse[WidgetDataResponse]:
    widget_repo = PostgresDashboardWidgetRepository(session)
    widget = await widget_repo.get_by_id(widget_id)
    if widget is None or widget.workspace_id != current_user.workspace_id or widget.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="DashboardWidget not found")

    data_service = _build_data_service(session, redis)
    data = await data_service.get_widget_data(current_user.workspace_id, widget.widget_type, config=widget.config)
    return ApiResponse(data=WidgetDataResponse(widget_type=widget.widget_type, data=data))


@router.post("/widgets", response_model=ApiResponse[DashboardWidgetResponse], status_code=status.HTTP_201_CREATED)
async def add_widget(
    payload: CreateWidgetRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.DASHBOARD_MANAGE))],
) -> ApiResponse[DashboardWidgetResponse]:
    service = _build_widget_service(session)
    widget = await service.add_widget(
        current_user.workspace_id, current_user.id, payload.widget_type, current_user.id,
        display_type=payload.display_type, title=payload.title, size=payload.size, config=payload.config,
    )
    await session.commit()
    return ApiResponse(data=DashboardWidgetResponse.model_validate(widget))


@router.patch("/widgets/{widget_id}", response_model=ApiResponse[DashboardWidgetResponse])
async def update_widget(
    widget_id: uuid.UUID,
    payload: UpdateWidgetRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.DASHBOARD_MANAGE))],
) -> ApiResponse[DashboardWidgetResponse]:
    service = _build_widget_service(session)
    try:
        widget = await service.update_widget(
            current_user.workspace_id, current_user.id, widget_id, current_user.id,
            title=payload.title, size=payload.size, display_type=payload.display_type,
            config=payload.config, is_visible=payload.is_visible,
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=DashboardWidgetResponse.model_validate(widget))


@router.put("/widgets/reorder", response_model=ApiResponse[DashboardWidgetListResponse])
async def reorder_widgets(
    payload: ReorderWidgetsRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.DASHBOARD_MANAGE))],
) -> ApiResponse[DashboardWidgetListResponse]:
    service = _build_widget_service(session)
    try:
        widgets = await service.reorder_widgets(
            current_user.workspace_id, current_user.id, payload.ordered_widget_ids, current_user.id
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(
        data=DashboardWidgetListResponse(items=[DashboardWidgetResponse.model_validate(w) for w in widgets])
    )


@router.delete("/widgets/{widget_id}", response_model=ApiResponse[dict])
async def remove_widget(
    widget_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.DASHBOARD_MANAGE))],
) -> ApiResponse[dict]:
    service = _build_widget_service(session)
    try:
        await service.remove_widget(current_user.workspace_id, current_user.id, widget_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data={"id": str(widget_id), "deleted": True})
