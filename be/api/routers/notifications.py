import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies.auth import require_permission
from api.dependencies.database import get_session
from api.schemas.common import ApiResponse
from api.schemas.notification import (
    ConfigureChannelRequest,
    CreateTemplateRequest,
    EnqueueNotificationRequest,
    NotificationChannelConfigResponse,
    NotificationListResponse,
    NotificationResponse,
    NotificationTemplateListResponse,
    NotificationTemplateResponse,
    ProcessRetriesResponse,
    UnreadCountResponse,
    UpdateTemplateRequest,
)
from application.services.notification_channel_config_service import NotificationChannelConfigService
from application.services.notification_dispatch_service import NotificationDispatchService
from application.services.notification_queue_service import NotificationQueueService
from application.services.notification_template_service import NotificationTemplateService
from config.settings import get_settings
from domain.entities.user import User
from domain.exceptions.errors import DuplicateEntityError, EntityNotFoundError
from domain.repositories.notification_sender import NotificationSender
from domain.value_objects.notification import NotificationChannel, NotificationStatus
from domain.value_objects.permissions import Permissions
from infrastructure.database.postgres.session import async_session_factory
from infrastructure.notifications.slack_sender import SlackNotificationSender
from infrastructure.notifications.smtp_email_sender import SmtpEmailSender
from infrastructure.notifications.system_notification_sender import SystemNotificationSender
from infrastructure.notifications.teams_sender import TeamsNotificationSender
from infrastructure.notifications.webhook_sender import WebhookNotificationSender
from infrastructure.repositories.postgres_audit_log_repository import PostgresAuditLogRepository
from infrastructure.repositories.postgres_notification_channel_config_repository import (
    PostgresNotificationChannelConfigRepository,
)
from infrastructure.repositories.postgres_notification_repository import (
    PostgresNotificationRepository,
)
from infrastructure.repositories.postgres_notification_template_repository import (
    PostgresNotificationTemplateRepository,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])


def _build_senders() -> dict[NotificationChannel, NotificationSender]:
    settings = get_settings()
    return {
        NotificationChannel.EMAIL: SmtpEmailSender(
            settings.smtp_host, settings.smtp_port, username=settings.smtp_username,
            password=settings.smtp_password, use_tls=settings.smtp_use_tls,
            from_address=settings.smtp_from_address,
        ),
        NotificationChannel.TEAMS: TeamsNotificationSender(settings.notification_http_timeout_seconds),
        NotificationChannel.SLACK: SlackNotificationSender(settings.notification_http_timeout_seconds),
        NotificationChannel.WEBHOOK: WebhookNotificationSender(settings.notification_http_timeout_seconds),
        NotificationChannel.SYSTEM: SystemNotificationSender(),
    }


def _build_queue_service(session: AsyncSession) -> NotificationQueueService:
    settings = get_settings()
    dispatch = NotificationDispatchService(
        _build_senders(), immediate_retry_attempts=settings.notification_immediate_retry_attempts,
    )
    return NotificationQueueService(
        notification_repository=PostgresNotificationRepository(session),
        template_repository=PostgresNotificationTemplateRepository(session),
        channel_config_repository=PostgresNotificationChannelConfigRepository(session),
        dispatch_service=dispatch,
        audit_log_repository=PostgresAuditLogRepository(session),
        retry_base_delay_seconds=settings.notification_retry_base_delay_seconds,
    )


def _build_template_service(session: AsyncSession) -> NotificationTemplateService:
    return NotificationTemplateService(
        PostgresNotificationTemplateRepository(session), PostgresAuditLogRepository(session)
    )


def _build_channel_config_service(session: AsyncSession) -> NotificationChannelConfigService:
    return NotificationChannelConfigService(
        PostgresNotificationChannelConfigRepository(session), PostgresAuditLogRepository(session)
    )


async def _send_in_new_session(notification_id: uuid.UUID, actor_id: uuid.UUID) -> None:
    """Background send (mirrors api/routers/rag.py's indexing task and api/
    routers/files.py's processing task): enqueue() returns immediately, the
    actual channel delivery + retry-state transitions happen after the
    response, in a fresh DB session."""
    async with async_session_factory() as session:
        service = _build_queue_service(session)
        await service.send(notification_id, actor_id)
        await session.commit()


@router.post("", response_model=ApiResponse[NotificationResponse], status_code=status.HTTP_201_CREATED)
async def enqueue_notification(
    payload: EnqueueNotificationRequest,
    background_tasks: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_SEND))],
) -> ApiResponse[NotificationResponse]:
    service = _build_queue_service(session)
    try:
        notification = await service.enqueue(
            current_user.workspace_id, payload.channel, payload.recipient, current_user.id,
            recipient_user_id=payload.recipient_user_id, template_code=payload.template_code,
            variables=payload.variables, subject=payload.subject, body=payload.body,
            max_retries=payload.max_retries,
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()

    background_tasks.add_task(_send_in_new_session, notification.id, current_user.id)

    return ApiResponse(data=NotificationResponse.model_validate(notification))


@router.get("", response_model=ApiResponse[NotificationListResponse])
async def list_notifications(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_READ))],
    channel: NotificationChannel | None = None,
    status_filter: Annotated[NotificationStatus | None, Query(alias="status")] = None,
    mine: bool = False,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[NotificationListResponse]:
    service = _build_queue_service(session)
    recipient_user_id = current_user.id if mine else None
    items, total = await service.list_notifications(
        current_user.workspace_id, channel=channel, status=status_filter,
        recipient_user_id=recipient_user_id, page=page, size=size,
    )
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=NotificationListResponse(
            items=[NotificationResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.get("/unread-count", response_model=ApiResponse[UnreadCountResponse])
async def get_unread_count(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_READ))],
) -> ApiResponse[UnreadCountResponse]:
    service = _build_queue_service(session)
    count = await service.unread_count(current_user.workspace_id, current_user.id)
    return ApiResponse(data=UnreadCountResponse(unread_count=count))


@router.get("/{notification_id}", response_model=ApiResponse[NotificationResponse])
async def get_notification(
    notification_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_READ))],
) -> ApiResponse[NotificationResponse]:
    service = _build_queue_service(session)
    try:
        notification = await service.get_notification(current_user.workspace_id, notification_id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ApiResponse(data=NotificationResponse.model_validate(notification))


@router.post("/{notification_id}/read", response_model=ApiResponse[NotificationResponse])
async def mark_notification_read(
    notification_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_READ))],
) -> ApiResponse[NotificationResponse]:
    service = _build_queue_service(session)
    try:
        notification = await service.mark_read(current_user.workspace_id, notification_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=NotificationResponse.model_validate(notification))


@router.post("/{notification_id}/retry", response_model=ApiResponse[NotificationResponse])
async def retry_notification(
    notification_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_RETRY))],
) -> ApiResponse[NotificationResponse]:
    service = _build_queue_service(session)
    try:
        notification = await service.retry_now(current_user.workspace_id, notification_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=NotificationResponse.model_validate(notification))


@router.post("/queue/process-retries", response_model=ApiResponse[ProcessRetriesResponse])
async def process_due_retries(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_RETRY))],
) -> ApiResponse[ProcessRetriesResponse]:
    """Drains due RETRYING notifications (docs 'Retry' bullet, delayed
    half). No in-process scheduler exists in this codebase - intended to be
    called by an external trigger (cron/k8s CronJob) or an admin action,
    not automatically."""
    service = _build_queue_service(session)
    processed = await service.process_due_retries(current_user.id)
    await session.commit()
    return ApiResponse(data=ProcessRetriesResponse(processed=processed))


# -- Templates ------------------------------------------------------------


@router.get("/templates", response_model=ApiResponse[NotificationTemplateListResponse])
async def list_templates(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_READ))],
    channel: NotificationChannel | None = None,
    page: int = Query(default=0, ge=0),
    size: int = Query(default=20, ge=1, le=100),
) -> ApiResponse[NotificationTemplateListResponse]:
    service = _build_template_service(session)
    items, total = await service.list_templates(current_user.workspace_id, channel=channel, page=page, size=size)
    total_pages = (total + size - 1) // size if size else 0
    return ApiResponse(
        data=NotificationTemplateListResponse(
            items=[NotificationTemplateResponse.model_validate(item) for item in items],
            page=page, size=size, total_elements=total, total_pages=total_pages,
        )
    )


@router.post(
    "/templates", response_model=ApiResponse[NotificationTemplateResponse], status_code=status.HTTP_201_CREATED
)
async def create_template(
    payload: CreateTemplateRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_MANAGE))],
) -> ApiResponse[NotificationTemplateResponse]:
    service = _build_template_service(session)
    try:
        template = await service.create_template(
            current_user.workspace_id, payload.code, payload.channel, payload.name,
            payload.body_template, current_user.id, subject_template=payload.subject_template,
        )
    except DuplicateEntityError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=NotificationTemplateResponse.model_validate(template))


@router.patch("/templates/{template_id}", response_model=ApiResponse[NotificationTemplateResponse])
async def update_template(
    template_id: uuid.UUID,
    payload: UpdateTemplateRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_MANAGE))],
) -> ApiResponse[NotificationTemplateResponse]:
    service = _build_template_service(session)
    try:
        template = await service.update_template(
            current_user.workspace_id, template_id, current_user.id, name=payload.name,
            subject_template=payload.subject_template, body_template=payload.body_template,
        )
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=NotificationTemplateResponse.model_validate(template))


@router.delete("/templates/{template_id}", response_model=ApiResponse[NotificationTemplateResponse])
async def deactivate_template(
    template_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_MANAGE))],
) -> ApiResponse[NotificationTemplateResponse]:
    service = _build_template_service(session)
    try:
        template = await service.deactivate_template(current_user.workspace_id, template_id, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=NotificationTemplateResponse.model_validate(template))


# -- Channel Configs -------------------------------------------------------


@router.get("/channels", response_model=ApiResponse[list[NotificationChannelConfigResponse]])
async def list_channel_configs(
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_MANAGE))],
) -> ApiResponse[list[NotificationChannelConfigResponse]]:
    service = _build_channel_config_service(session)
    configs = await service.list_channel_configs(current_user.workspace_id)
    return ApiResponse(data=[NotificationChannelConfigResponse.model_validate(c) for c in configs])


@router.post("/channels", response_model=ApiResponse[NotificationChannelConfigResponse])
async def configure_channel(
    payload: ConfigureChannelRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_MANAGE))],
) -> ApiResponse[NotificationChannelConfigResponse]:
    service = _build_channel_config_service(session)
    try:
        config = await service.configure_channel(
            current_user.workspace_id, payload.channel, payload.webhook_url, current_user.id,
            extra_headers=payload.extra_headers,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=NotificationChannelConfigResponse.model_validate(config))


@router.delete("/channels/{channel}", response_model=ApiResponse[NotificationChannelConfigResponse])
async def deactivate_channel(
    channel: NotificationChannel,
    session: Annotated[AsyncSession, Depends(get_session)],
    current_user: Annotated[User, Depends(require_permission(Permissions.NOTIFICATION_MANAGE))],
) -> ApiResponse[NotificationChannelConfigResponse]:
    service = _build_channel_config_service(session)
    try:
        config = await service.deactivate_channel(current_user.workspace_id, channel, current_user.id)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await session.commit()
    return ApiResponse(data=NotificationChannelConfigResponse.model_validate(config))
