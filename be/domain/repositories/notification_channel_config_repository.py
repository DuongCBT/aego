import uuid
from abc import ABC, abstractmethod

from domain.entities.notification import NotificationChannelConfig
from domain.value_objects.notification import NotificationChannel


class NotificationChannelConfigRepository(ABC):
    @abstractmethod
    async def get_by_id(self, config_id: uuid.UUID) -> NotificationChannelConfig | None: ...

    @abstractmethod
    async def get_by_channel(
        self, workspace_id: uuid.UUID, channel: NotificationChannel
    ) -> NotificationChannelConfig | None: ...

    @abstractmethod
    async def list_by_workspace(self, workspace_id: uuid.UUID) -> list[NotificationChannelConfig]: ...

    @abstractmethod
    async def add(self, config: NotificationChannelConfig) -> None: ...

    @abstractmethod
    async def update(self, config: NotificationChannelConfig) -> None: ...
