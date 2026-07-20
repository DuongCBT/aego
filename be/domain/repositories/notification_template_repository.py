import uuid
from abc import ABC, abstractmethod

from domain.entities.notification import NotificationTemplate
from domain.value_objects.notification import NotificationChannel


class NotificationTemplateRepository(ABC):
    @abstractmethod
    async def get_by_id(self, template_id: uuid.UUID) -> NotificationTemplate | None: ...

    @abstractmethod
    async def get_by_code(
        self, workspace_id: uuid.UUID, code: str, channel: NotificationChannel
    ) -> NotificationTemplate | None: ...

    @abstractmethod
    async def list_by_workspace(
        self, workspace_id: uuid.UUID, *, channel: NotificationChannel | None = None,
        page: int = 0, size: int = 20,
    ) -> tuple[list[NotificationTemplate], int]: ...

    @abstractmethod
    async def add(self, template: NotificationTemplate) -> None: ...

    @abstractmethod
    async def update(self, template: NotificationTemplate) -> None: ...
