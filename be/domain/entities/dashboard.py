import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from domain.value_objects.dashboard import DEFAULT_DISPLAY_TYPE_BY_WIDGET_TYPE, WidgetDisplayType, WidgetSize, WidgetType


@dataclass(slots=True)
class DashboardWidget:
    """A single persisted widget in a user's Executive Dashboard layout.
    Purely layout/config metadata — the actual data it displays is computed
    live by DashboardDataService, never stored here (docs/05-database/08-
    redis-design.md §5 caches the computed data separately, keyed by
    workspace + widget_type, not by this row)."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    user_id: uuid.UUID
    widget_type: WidgetType
    display_type: WidgetDisplayType
    title: str
    position: int
    size: WidgetSize
    config: dict[str, Any] = field(default_factory=dict)
    is_visible: bool = True
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: uuid.UUID | None = None
    updated_by: uuid.UUID | None = None

    @classmethod
    def create(
        cls,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        widget_type: WidgetType,
        actor_id: uuid.UUID,
        *,
        display_type: WidgetDisplayType | None = None,
        title: str | None = None,
        position: int = 0,
        size: WidgetSize = WidgetSize.MEDIUM,
        config: dict[str, Any] | None = None,
    ) -> "DashboardWidget":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            user_id=user_id,
            widget_type=widget_type,
            display_type=display_type or DEFAULT_DISPLAY_TYPE_BY_WIDGET_TYPE[widget_type],
            title=title or widget_type.value.replace("_", " ").title(),
            position=position,
            size=size,
            config=config or {},
            created_at=now,
            updated_at=now,
            created_by=actor_id,
            updated_by=actor_id,
        )

    def move_to(self, position: int, actor_id: uuid.UUID) -> None:
        self.position = position
        self._touch(actor_id)

    def resize(self, size: WidgetSize, actor_id: uuid.UUID) -> None:
        self.size = size
        self._touch(actor_id)

    def rename(self, title: str, actor_id: uuid.UUID) -> None:
        self.title = title
        self._touch(actor_id)

    def set_display_type(self, display_type: WidgetDisplayType, actor_id: uuid.UUID) -> None:
        self.display_type = display_type
        self._touch(actor_id)

    def update_config(self, config: dict[str, Any], actor_id: uuid.UUID) -> None:
        self.config = config
        self._touch(actor_id)

    def set_visibility(self, is_visible: bool, actor_id: uuid.UUID) -> None:
        self.is_visible = is_visible
        self._touch(actor_id)

    def _touch(self, actor_id: uuid.UUID) -> None:
        self.updated_at = datetime.now(timezone.utc)
        self.updated_by = actor_id
