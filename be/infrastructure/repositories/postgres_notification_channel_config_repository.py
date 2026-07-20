import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.notification import NotificationChannelConfig
from domain.repositories.notification_channel_config_repository import (
    NotificationChannelConfigRepository,
)
from domain.value_objects.notification import NotificationChannel
from infrastructure.database.postgres.models.notification import NotificationChannelConfigModel


class PostgresNotificationChannelConfigRepository(NotificationChannelConfigRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, config_id: uuid.UUID) -> NotificationChannelConfig | None:
        model = await self._session.get(NotificationChannelConfigModel, config_id)
        return _to_entity(model) if model else None

    async def get_by_channel(
        self, workspace_id: uuid.UUID, channel: NotificationChannel
    ) -> NotificationChannelConfig | None:
        stmt = select(NotificationChannelConfigModel).where(
            NotificationChannelConfigModel.workspace_id == workspace_id,
            NotificationChannelConfigModel.channel == channel.value,
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _to_entity(model) if model else None

    async def list_by_workspace(self, workspace_id: uuid.UUID) -> list[NotificationChannelConfig]:
        stmt = select(NotificationChannelConfigModel).where(
            NotificationChannelConfigModel.workspace_id == workspace_id
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def add(self, config: NotificationChannelConfig) -> None:
        self._session.add(
            NotificationChannelConfigModel(
                id=config.id, workspace_id=config.workspace_id, channel=config.channel.value,
                webhook_url=config.webhook_url, extra_headers=config.extra_headers,
                is_active=config.is_active, created_by=config.created_by,
                updated_by=config.updated_by,
            )
        )
        await self._session.flush()

    async def update(self, config: NotificationChannelConfig) -> None:
        model = await self._session.get(NotificationChannelConfigModel, config.id)
        if model is None:
            return
        model.webhook_url = config.webhook_url
        model.extra_headers = config.extra_headers
        model.is_active = config.is_active
        model.updated_by = config.updated_by
        await self._session.flush()


def _to_entity(model: NotificationChannelConfigModel) -> NotificationChannelConfig:
    return NotificationChannelConfig(
        id=model.id, workspace_id=model.workspace_id, channel=NotificationChannel(model.channel),
        webhook_url=model.webhook_url, extra_headers=dict(model.extra_headers),
        is_active=model.is_active, created_at=model.created_at, updated_at=model.updated_at,
        created_by=model.created_by, updated_by=model.updated_by,
    )
