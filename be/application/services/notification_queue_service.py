import uuid
from datetime import datetime, timezone
from typing import Any

from application.services.notification_dispatch_service import NotificationDispatchService
from domain.entities.audit_log import AuditLog
from domain.entities.notification import Notification
from domain.exceptions.errors import (
    EntityNotFoundError,
    NotificationDeliveryError,
    NotificationDeliveryTransientError,
)
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.notification_channel_config_repository import (
    NotificationChannelConfigRepository,
)
from domain.repositories.notification_repository import NotificationRepository
from domain.repositories.notification_template_repository import NotificationTemplateRepository
from domain.services.notification_template_renderer import render_template
from domain.value_objects.notification import (
    CHANNEL_CONFIGS_REQUIRE_ENDPOINT,
    NotificationChannel,
    NotificationStatus,
)


class NotificationQueueService:
    """Queue: a durable Postgres-backed queue (Notification rows), not an
    in-memory/Redis one (docs/05-database/08-redis-design.md §5 explicitly
    defers Pub/Sub fan-out to 'Future'). enqueue() persists PENDING and
    returns immediately; the caller (a router) schedules send() as a
    background task, the same split RAG/File modules use for their own
    background pipelines."""

    def __init__(
        self,
        notification_repository: NotificationRepository,
        template_repository: NotificationTemplateRepository,
        channel_config_repository: NotificationChannelConfigRepository,
        dispatch_service: NotificationDispatchService,
        audit_log_repository: AuditLogRepository,
        *,
        retry_base_delay_seconds: float,
    ) -> None:
        self._notifications = notification_repository
        self._templates = template_repository
        self._configs = channel_config_repository
        self._dispatch = dispatch_service
        self._audit_logs = audit_log_repository
        self._retry_base_delay_seconds = retry_base_delay_seconds

    async def enqueue(
        self,
        workspace_id: uuid.UUID,
        channel: NotificationChannel,
        recipient: str,
        actor_id: uuid.UUID,
        *,
        recipient_user_id: uuid.UUID | None = None,
        template_code: str | None = None,
        variables: dict[str, Any] | None = None,
        subject: str | None = None,
        body: str | None = None,
        max_retries: int = 3,
    ) -> Notification:
        variables = variables or {}
        if template_code is not None:
            template = await self._templates.get_by_code(workspace_id, template_code, channel)
            if template is None or not template.is_active:
                raise EntityNotFoundError("NotificationTemplate", f"{template_code}/{channel.value}")
            subject = (
                render_template(template.subject_template, variables)
                if template.subject_template else None
            )
            body = render_template(template.body_template, variables)
        elif body is None:
            raise ValueError("Either template_code or body must be provided")

        notification = Notification.create(
            workspace_id, channel, recipient, body, recipient_user_id=recipient_user_id,
            template_code=template_code, subject=subject, variables=variables,
            max_retries=max_retries, created_by=actor_id,
        )
        await self._notifications.add(notification)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "Notification", notification.id, "NOTIFICATION_QUEUED",
                {"channel": channel.value, "templateCode": template_code},
            )
        )
        return notification

    async def send(self, notification_id: uuid.UUID, actor_id: uuid.UUID) -> Notification | None:
        """Returns None only when the notification no longer exists (a
        background task racing a scenario with no delete path today, kept
        defensive to match the RAG/File modules' same background-task
        pattern)."""
        notification = await self._notifications.get_by_id(notification_id)
        if notification is None:
            return None

        config = None
        if notification.channel in CHANNEL_CONFIGS_REQUIRE_ENDPOINT:
            config = await self._configs.get_by_channel(notification.workspace_id, notification.channel)

        notification.mark_sending()
        await self._notifications.update(notification)

        try:
            await self._dispatch.dispatch(notification, config)
        except NotificationDeliveryTransientError as exc:
            notification.mark_failed(
                str(exc), retryable=True, base_delay_seconds=self._retry_base_delay_seconds
            )
            await self._notifications.update(notification)
            action = (
                "NOTIFICATION_RETRY_SCHEDULED"
                if notification.status == NotificationStatus.RETRYING else "NOTIFICATION_FAILED"
            )
            await self._audit_logs.add(
                AuditLog.record(
                    actor_id, "Notification", notification.id, action,
                    {"error": str(exc), "retryCount": notification.retry_count},
                )
            )
            return notification
        except NotificationDeliveryError as exc:
            notification.mark_failed(
                str(exc), retryable=False, base_delay_seconds=self._retry_base_delay_seconds
            )
            await self._notifications.update(notification)
            await self._audit_logs.add(
                AuditLog.record(
                    actor_id, "Notification", notification.id, "NOTIFICATION_FAILED", {"error": str(exc)}
                )
            )
            return notification

        notification.mark_sent()
        await self._notifications.update(notification)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "Notification", notification.id, "NOTIFICATION_SENT",
                {"channel": notification.channel.value},
            )
        )
        return notification

    async def process_due_retries(self, actor_id: uuid.UUID, *, limit: int = 100) -> int:
        """Drains the delayed-retry half of the Queue: RETRYING notifications
        whose next_retry_at has passed. No in-process scheduler exists in
        this codebase (no APScheduler/Celery) - this method is meant to be
        invoked by an external trigger (an admin action, or a cron job/k8s
        CronJob hitting the API endpoint that wraps this), not by a timer
        inside the app itself. Flagged explicitly rather than silently
        assuming automatic retry happens."""
        due = await self._notifications.list_due_retries(datetime.now(timezone.utc), limit=limit)
        for notification in due:
            await self.send(notification.id, actor_id)
        return len(due)

    async def retry_now(
        self, workspace_id: uuid.UUID, notification_id: uuid.UUID, actor_id: uuid.UUID
    ) -> Notification:
        """Manual retry (docs 'Retry' bullet): forces one more attempt even
        after a terminal FAILED state, for an operator who has since fixed
        the underlying problem (e.g. reconfigured a webhook URL)."""
        notification = await self._require_notification(workspace_id, notification_id)
        notification.reset_for_manual_retry()
        await self._notifications.update(notification)
        result = await self.send(notification_id, actor_id)
        assert result is not None  # just fetched it above; cannot have vanished
        return result

    async def get_notification(self, workspace_id: uuid.UUID, notification_id: uuid.UUID) -> Notification:
        return await self._require_notification(workspace_id, notification_id)

    async def list_notifications(
        self,
        workspace_id: uuid.UUID,
        *,
        channel: NotificationChannel | None = None,
        status: NotificationStatus | None = None,
        recipient_user_id: uuid.UUID | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[Notification], int]:
        return await self._notifications.list_by_workspace(
            workspace_id, channel=channel, status=status, recipient_user_id=recipient_user_id,
            page=page, size=size,
        )

    async def mark_read(
        self, workspace_id: uuid.UUID, notification_id: uuid.UUID, user_id: uuid.UUID
    ) -> Notification:
        notification = await self._require_notification(workspace_id, notification_id)
        if notification.channel != NotificationChannel.SYSTEM or notification.recipient_user_id != user_id:
            raise EntityNotFoundError("Notification", str(notification_id))
        notification.mark_read()
        await self._notifications.update(notification)
        return notification

    async def unread_count(self, workspace_id: uuid.UUID, user_id: uuid.UUID) -> int:
        return await self._notifications.count_unread(workspace_id, user_id)

    async def _require_notification(
        self, workspace_id: uuid.UUID, notification_id: uuid.UUID
    ) -> Notification:
        notification = await self._notifications.get_by_id(notification_id)
        if notification is None or notification.workspace_id != workspace_id:
            raise EntityNotFoundError("Notification", str(notification_id))
        return notification
