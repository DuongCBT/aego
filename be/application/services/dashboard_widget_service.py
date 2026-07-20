import uuid
from typing import Any

from domain.entities.audit_log import AuditLog
from domain.entities.dashboard import DashboardWidget
from domain.exceptions.errors import EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.dashboard_widget_repository import DashboardWidgetRepository
from domain.value_objects.dashboard import WidgetDisplayType, WidgetSize, WidgetType

# Provisioned once, in this order, the first time a user has zero widgets -
# so a new user lands on a populated dashboard instead of a blank page.
# Matches all 5 content bullets (Policy Health, Compliance Score, Recent
# Activity, Top Risk, AI Usage); default display_type per
# DEFAULT_DISPLAY_TYPE_BY_WIDGET_TYPE.
_DEFAULT_WIDGET_TYPES: tuple[WidgetType, ...] = (
    WidgetType.POLICY_HEALTH,
    WidgetType.COMPLIANCE_SCORE,
    WidgetType.TOP_RISK,
    WidgetType.RECENT_ACTIVITY,
    WidgetType.AI_USAGE,
)


class DashboardWidgetService:
    """Widget bullet: per-user, persisted, configurable dashboard layout.
    Owns layout/config CRUD only - the data each widget displays is
    computed by DashboardDataService, kept deliberately separate so the
    (cheap, per-user) layout read never blocks on the (potentially
    expensive, per-workspace) data aggregation."""

    def __init__(
        self, widget_repository: DashboardWidgetRepository, audit_log_repository: AuditLogRepository
    ) -> None:
        self._widgets = widget_repository
        self._audit_logs = audit_log_repository

    async def list_widgets(self, workspace_id: uuid.UUID, user_id: uuid.UUID) -> list[DashboardWidget]:
        widgets = await self._widgets.list_by_user(workspace_id, user_id)
        if widgets:
            return widgets
        return await self._provision_defaults(workspace_id, user_id)

    async def add_widget(
        self,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        widget_type: WidgetType,
        actor_id: uuid.UUID,
        *,
        display_type: WidgetDisplayType | None = None,
        title: str | None = None,
        size: WidgetSize = WidgetSize.MEDIUM,
        config: dict[str, Any] | None = None,
    ) -> DashboardWidget:
        existing = await self._widgets.list_by_user(workspace_id, user_id)
        widget = DashboardWidget.create(
            workspace_id, user_id, widget_type, actor_id,
            display_type=display_type, title=title, position=len(existing), size=size, config=config,
        )
        await self._widgets.add(widget)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "DashboardWidget", widget.id, "DASHBOARD_WIDGET_ADDED",
                {"widgetType": widget_type.value}, workspace_id=workspace_id,
            )
        )
        return widget

    async def update_widget(
        self,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        widget_id: uuid.UUID,
        actor_id: uuid.UUID,
        *,
        title: str | None = None,
        size: WidgetSize | None = None,
        display_type: WidgetDisplayType | None = None,
        config: dict[str, Any] | None = None,
        is_visible: bool | None = None,
    ) -> DashboardWidget:
        widget = await self._require_widget(workspace_id, user_id, widget_id)
        if title is not None:
            widget.rename(title, actor_id)
        if size is not None:
            widget.resize(size, actor_id)
        if display_type is not None:
            widget.set_display_type(display_type, actor_id)
        if config is not None:
            widget.update_config(config, actor_id)
        if is_visible is not None:
            widget.set_visibility(is_visible, actor_id)
        await self._widgets.update(widget)
        return widget

    async def remove_widget(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, widget_id: uuid.UUID, actor_id: uuid.UUID
    ) -> None:
        widget = await self._require_widget(workspace_id, user_id, widget_id)
        await self._widgets.delete(widget.id)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "DashboardWidget", widget.id, "DASHBOARD_WIDGET_REMOVED",
                {"widgetType": widget.widget_type.value}, workspace_id=workspace_id,
            )
        )

    async def reorder_widgets(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, ordered_widget_ids: list[uuid.UUID], actor_id: uuid.UUID
    ) -> list[DashboardWidget]:
        widgets_by_id = {w.id: w for w in await self._widgets.list_by_user(workspace_id, user_id)}
        missing = [str(wid) for wid in ordered_widget_ids if wid not in widgets_by_id]
        if missing:
            raise EntityNotFoundError("DashboardWidget", ", ".join(missing))

        for position, widget_id in enumerate(ordered_widget_ids):
            widget = widgets_by_id[widget_id]
            widget.move_to(position, actor_id)
            await self._widgets.update(widget)
        return [widgets_by_id[wid] for wid in ordered_widget_ids]

    async def _provision_defaults(self, workspace_id: uuid.UUID, user_id: uuid.UUID) -> list[DashboardWidget]:
        provisioned = []
        for position, widget_type in enumerate(_DEFAULT_WIDGET_TYPES):
            widget = DashboardWidget.create(workspace_id, user_id, widget_type, user_id, position=position)
            await self._widgets.add(widget)
            provisioned.append(widget)
        return provisioned

    async def _require_widget(
        self, workspace_id: uuid.UUID, user_id: uuid.UUID, widget_id: uuid.UUID
    ) -> DashboardWidget:
        widget = await self._widgets.get_by_id(widget_id)
        if widget is None or widget.workspace_id != workspace_id or widget.user_id != user_id:
            raise EntityNotFoundError("DashboardWidget", str(widget_id))
        return widget
