import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.dashboard import DashboardWidget
from domain.repositories.dashboard_widget_repository import DashboardWidgetRepository
from domain.value_objects.dashboard import WidgetDisplayType, WidgetSize, WidgetType
from infrastructure.database.postgres.models.dashboard import DashboardWidgetModel


class PostgresDashboardWidgetRepository(DashboardWidgetRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, widget_id: uuid.UUID) -> DashboardWidget | None:
        model = await self._session.get(DashboardWidgetModel, widget_id)
        return _to_entity(model) if model else None

    async def list_by_user(self, workspace_id: uuid.UUID, user_id: uuid.UUID) -> list[DashboardWidget]:
        stmt = (
            select(DashboardWidgetModel)
            .where(DashboardWidgetModel.workspace_id == workspace_id, DashboardWidgetModel.user_id == user_id)
            .order_by(DashboardWidgetModel.position.asc())
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def add(self, widget: DashboardWidget) -> None:
        self._session.add(
            DashboardWidgetModel(
                id=widget.id,
                workspace_id=widget.workspace_id,
                user_id=widget.user_id,
                widget_type=widget.widget_type.value,
                display_type=widget.display_type.value,
                title=widget.title,
                position=widget.position,
                size=widget.size.value,
                config=widget.config,
                is_visible=widget.is_visible,
                created_by=widget.created_by,
                updated_by=widget.updated_by,
            )
        )
        await self._session.flush()

    async def update(self, widget: DashboardWidget) -> None:
        model = await self._session.get(DashboardWidgetModel, widget.id)
        if model is None:
            return
        model.display_type = widget.display_type.value
        model.title = widget.title
        model.position = widget.position
        model.size = widget.size.value
        model.config = widget.config
        model.is_visible = widget.is_visible
        model.updated_by = widget.updated_by
        await self._session.flush()

    async def delete(self, widget_id: uuid.UUID) -> None:
        await self._session.execute(delete(DashboardWidgetModel).where(DashboardWidgetModel.id == widget_id))
        await self._session.flush()


def _to_entity(model: DashboardWidgetModel) -> DashboardWidget:
    return DashboardWidget(
        id=model.id,
        workspace_id=model.workspace_id,
        user_id=model.user_id,
        widget_type=WidgetType(model.widget_type),
        display_type=WidgetDisplayType(model.display_type),
        title=model.title,
        position=model.position,
        size=WidgetSize(model.size),
        config=model.config,
        is_visible=model.is_visible,
        created_at=model.created_at,
        updated_at=model.updated_at,
        created_by=model.created_by,
        updated_by=model.updated_by,
    )
