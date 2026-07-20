import uuid
from abc import ABC, abstractmethod

from domain.entities.dashboard import DashboardWidget


class DashboardWidgetRepository(ABC):
    @abstractmethod
    async def get_by_id(self, widget_id: uuid.UUID) -> DashboardWidget | None: ...

    @abstractmethod
    async def list_by_user(self, workspace_id: uuid.UUID, user_id: uuid.UUID) -> list[DashboardWidget]:
        """Ordered by position ascending."""

    @abstractmethod
    async def add(self, widget: DashboardWidget) -> None: ...

    @abstractmethod
    async def update(self, widget: DashboardWidget) -> None: ...

    @abstractmethod
    async def delete(self, widget_id: uuid.UUID) -> None: ...
