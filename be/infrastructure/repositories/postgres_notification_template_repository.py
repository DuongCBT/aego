import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.notification import NotificationTemplate
from domain.repositories.notification_template_repository import NotificationTemplateRepository
from domain.value_objects.notification import NotificationChannel
from infrastructure.database.postgres.models.notification import NotificationTemplateModel


class PostgresNotificationTemplateRepository(NotificationTemplateRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, template_id: uuid.UUID) -> NotificationTemplate | None:
        model = await self._session.get(NotificationTemplateModel, template_id)
        return _to_entity(model) if model else None

    async def get_by_code(
        self, workspace_id: uuid.UUID, code: str, channel: NotificationChannel
    ) -> NotificationTemplate | None:
        stmt = select(NotificationTemplateModel).where(
            NotificationTemplateModel.workspace_id == workspace_id,
            NotificationTemplateModel.code == code,
            NotificationTemplateModel.channel == channel.value,
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _to_entity(model) if model else None

    async def list_by_workspace(
        self, workspace_id: uuid.UUID, *, channel: NotificationChannel | None = None,
        page: int = 0, size: int = 20,
    ) -> tuple[list[NotificationTemplate], int]:
        conditions = [NotificationTemplateModel.workspace_id == workspace_id]
        if channel is not None:
            conditions.append(NotificationTemplateModel.channel == channel.value)

        count_stmt = select(func.count()).select_from(NotificationTemplateModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(NotificationTemplateModel)
            .where(*conditions)
            .order_by(NotificationTemplateModel.name)
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_to_entity(model) for model in result.scalars().all()]
        return items, total

    async def add(self, template: NotificationTemplate) -> None:
        self._session.add(
            NotificationTemplateModel(
                id=template.id, workspace_id=template.workspace_id, code=template.code,
                channel=template.channel.value, name=template.name,
                subject_template=template.subject_template, body_template=template.body_template,
                is_active=template.is_active, created_by=template.created_by,
                updated_by=template.updated_by,
            )
        )
        await self._session.flush()

    async def update(self, template: NotificationTemplate) -> None:
        model = await self._session.get(NotificationTemplateModel, template.id)
        if model is None:
            return
        model.name = template.name
        model.subject_template = template.subject_template
        model.body_template = template.body_template
        model.is_active = template.is_active
        model.updated_by = template.updated_by
        await self._session.flush()


def _to_entity(model: NotificationTemplateModel) -> NotificationTemplate:
    return NotificationTemplate(
        id=model.id, workspace_id=model.workspace_id, code=model.code,
        channel=NotificationChannel(model.channel), name=model.name,
        body_template=model.body_template, is_active=model.is_active,
        created_at=model.created_at, updated_at=model.updated_at,
        subject_template=model.subject_template, created_by=model.created_by,
        updated_by=model.updated_by,
    )
