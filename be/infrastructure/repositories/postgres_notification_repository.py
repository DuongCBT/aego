import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.notification import Notification
from domain.repositories.notification_repository import NotificationRepository
from domain.value_objects.notification import NotificationChannel, NotificationStatus
from infrastructure.database.postgres.models.notification import NotificationModel


class PostgresNotificationRepository(NotificationRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, notification_id: uuid.UUID) -> Notification | None:
        model = await self._session.get(NotificationModel, notification_id)
        return _to_entity(model) if model else None

    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        channel: NotificationChannel | None = None,
        status: NotificationStatus | None = None,
        recipient_user_id: uuid.UUID | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[Notification], int]:
        conditions = [NotificationModel.workspace_id == workspace_id]
        if channel is not None:
            conditions.append(NotificationModel.channel == channel.value)
        if status is not None:
            conditions.append(NotificationModel.status == status.value)
        if recipient_user_id is not None:
            conditions.append(NotificationModel.recipient_user_id == recipient_user_id)

        count_stmt = select(func.count()).select_from(NotificationModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(NotificationModel)
            .where(*conditions)
            .order_by(NotificationModel.created_at.desc())
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_to_entity(model) for model in result.scalars().all()]
        return items, total

    async def list_due_retries(self, now: datetime, *, limit: int = 100) -> list[Notification]:
        stmt = (
            select(NotificationModel)
            .where(
                NotificationModel.status == NotificationStatus.RETRYING.value,
                NotificationModel.next_retry_at <= now,
            )
            .order_by(NotificationModel.next_retry_at)
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def count_unread(self, workspace_id: uuid.UUID, recipient_user_id: uuid.UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(NotificationModel)
            .where(
                NotificationModel.workspace_id == workspace_id,
                NotificationModel.channel == NotificationChannel.SYSTEM.value,
                NotificationModel.recipient_user_id == recipient_user_id,
                NotificationModel.read_at.is_(None),
            )
        )
        return (await self._session.execute(stmt)).scalar_one()

    async def add(self, notification: Notification) -> None:
        self._session.add(
            NotificationModel(
                id=notification.id, workspace_id=notification.workspace_id,
                channel=notification.channel.value, recipient=notification.recipient,
                recipient_user_id=notification.recipient_user_id,
                template_code=notification.template_code, subject=notification.subject,
                body=notification.body, variables=notification.variables,
                status=notification.status.value, retry_count=notification.retry_count,
                max_retries=notification.max_retries, next_retry_at=notification.next_retry_at,
                last_error=notification.last_error, sent_at=notification.sent_at,
                read_at=notification.read_at, created_by=notification.created_by,
            )
        )
        await self._session.flush()

    async def update(self, notification: Notification) -> None:
        model = await self._session.get(NotificationModel, notification.id)
        if model is None:
            return
        model.status = notification.status.value
        model.retry_count = notification.retry_count
        model.next_retry_at = notification.next_retry_at
        model.last_error = notification.last_error
        model.sent_at = notification.sent_at
        model.read_at = notification.read_at
        await self._session.flush()


def _to_entity(model: NotificationModel) -> Notification:
    return Notification(
        id=model.id, workspace_id=model.workspace_id, channel=NotificationChannel(model.channel),
        recipient=model.recipient, body=model.body, status=NotificationStatus(model.status),
        retry_count=model.retry_count, max_retries=model.max_retries, created_at=model.created_at,
        recipient_user_id=model.recipient_user_id, template_code=model.template_code,
        subject=model.subject, variables=dict(model.variables), next_retry_at=model.next_retry_at,
        last_error=model.last_error, sent_at=model.sent_at, read_at=model.read_at,
        created_by=model.created_by,
    )
