import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.notification import NotificationChannelConfig
from domain.exceptions.errors import EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.notification_channel_config_repository import (
    NotificationChannelConfigRepository,
)
from domain.value_objects.notification import CHANNEL_CONFIGS_REQUIRE_ENDPOINT, NotificationChannel


class NotificationChannelConfigService:
    """Per-workspace Teams/Slack/Webhook integration endpoints. Email has no
    config row here - it is configured system-wide via config.settings."""

    def __init__(
        self, config_repository: NotificationChannelConfigRepository, audit_log_repository: AuditLogRepository,
    ) -> None:
        self._configs = config_repository
        self._audit_logs = audit_log_repository

    async def configure_channel(
        self,
        workspace_id: uuid.UUID,
        channel: NotificationChannel,
        webhook_url: str,
        actor_id: uuid.UUID,
        *,
        extra_headers: dict[str, str] | None = None,
    ) -> NotificationChannelConfig:
        if channel not in CHANNEL_CONFIGS_REQUIRE_ENDPOINT:
            raise ValueError(f"{channel.value} does not use a channel config (no endpoint to configure)")

        existing = await self._configs.get_by_channel(workspace_id, channel)
        if existing is not None:
            existing.webhook_url = webhook_url
            existing.extra_headers = extra_headers or {}
            existing.is_active = True
            existing.updated_by = actor_id
            await self._configs.update(existing)
            await self._audit_logs.add(
                AuditLog.record(
                    actor_id, "NotificationChannelConfig", existing.id,
                    "NOTIFICATION_CHANNEL_CONFIG_UPDATED", {"channel": channel.value},
                )
            )
            return existing

        config = NotificationChannelConfig.create(
            workspace_id, channel, webhook_url, extra_headers=extra_headers, created_by=actor_id,
        )
        await self._configs.add(config)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "NotificationChannelConfig", config.id, "NOTIFICATION_CHANNEL_CONFIG_CREATED",
                {"channel": channel.value},
            )
        )
        return config

    async def deactivate_channel(
        self, workspace_id: uuid.UUID, channel: NotificationChannel, actor_id: uuid.UUID
    ) -> NotificationChannelConfig:
        config = await self._configs.get_by_channel(workspace_id, channel)
        if config is None:
            raise EntityNotFoundError("NotificationChannelConfig", channel.value)
        config.deactivate(actor_id)
        await self._configs.update(config)
        return config

    async def list_channel_configs(self, workspace_id: uuid.UUID) -> list[NotificationChannelConfig]:
        return await self._configs.list_by_workspace(workspace_id)

    async def get_channel_config(
        self, workspace_id: uuid.UUID, channel: NotificationChannel
    ) -> NotificationChannelConfig | None:
        return await self._configs.get_by_channel(workspace_id, channel)
