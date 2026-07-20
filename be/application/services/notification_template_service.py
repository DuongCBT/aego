import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.notification import NotificationTemplate
from domain.exceptions.errors import DuplicateEntityError, EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.notification_template_repository import NotificationTemplateRepository
from domain.value_objects.notification import NotificationChannel


class NotificationTemplateService:
    """Template bullet: CRUD for the per-workspace, per-channel content
    catalog that NotificationQueueService.enqueue() renders against."""

    def __init__(
        self, template_repository: NotificationTemplateRepository, audit_log_repository: AuditLogRepository,
    ) -> None:
        self._templates = template_repository
        self._audit_logs = audit_log_repository

    async def create_template(
        self,
        workspace_id: uuid.UUID,
        code: str,
        channel: NotificationChannel,
        name: str,
        body_template: str,
        actor_id: uuid.UUID,
        *,
        subject_template: str | None = None,
    ) -> NotificationTemplate:
        existing = await self._templates.get_by_code(workspace_id, code, channel)
        if existing is not None:
            raise DuplicateEntityError("NotificationTemplate", "code", f"{code}/{channel.value}")

        template = NotificationTemplate.create(
            workspace_id, code, channel, name, body_template,
            subject_template=subject_template, created_by=actor_id,
        )
        await self._templates.add(template)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "NotificationTemplate", template.id, "NOTIFICATION_TEMPLATE_CREATED",
                {"code": code, "channel": channel.value},
            )
        )
        return template

    async def update_template(
        self,
        workspace_id: uuid.UUID,
        template_id: uuid.UUID,
        actor_id: uuid.UUID,
        *,
        name: str | None = None,
        subject_template: str | None = None,
        body_template: str | None = None,
    ) -> NotificationTemplate:
        template = await self._require_template(workspace_id, template_id)
        template.update_content(
            name=name, subject_template=subject_template, body_template=body_template, actor_id=actor_id,
        )
        await self._templates.update(template)
        return template

    async def deactivate_template(
        self, workspace_id: uuid.UUID, template_id: uuid.UUID, actor_id: uuid.UUID
    ) -> NotificationTemplate:
        template = await self._require_template(workspace_id, template_id)
        template.deactivate(actor_id)
        await self._templates.update(template)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "NotificationTemplate", template.id, "NOTIFICATION_TEMPLATE_DEACTIVATED", {}
            )
        )
        return template

    async def get_template(self, workspace_id: uuid.UUID, template_id: uuid.UUID) -> NotificationTemplate:
        return await self._require_template(workspace_id, template_id)

    async def list_templates(
        self, workspace_id: uuid.UUID, *, channel: NotificationChannel | None = None,
        page: int = 0, size: int = 20,
    ) -> tuple[list[NotificationTemplate], int]:
        return await self._templates.list_by_workspace(workspace_id, channel=channel, page=page, size=size)

    async def _require_template(
        self, workspace_id: uuid.UUID, template_id: uuid.UUID
    ) -> NotificationTemplate:
        template = await self._templates.get_by_id(template_id)
        if template is None or template.workspace_id != workspace_id:
            raise EntityNotFoundError("NotificationTemplate", str(template_id))
        return template
