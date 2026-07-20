import uuid
from abc import ABC, abstractmethod
from datetime import datetime

from domain.entities.notification import Notification
from domain.value_objects.notification import NotificationChannel, NotificationStatus


class NotificationRepository(ABC):
    @abstractmethod
    async def get_by_id(self, notification_id: uuid.UUID) -> Notification | None: ...

    @abstractmethod
    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        channel: NotificationChannel | None = None,
        status: NotificationStatus | None = None,
        recipient_user_id: uuid.UUID | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[Notification], int]: ...

    @abstractmethod
    async def list_due_retries(self, now: datetime, *, limit: int = 100) -> list[Notification]:
        """Notifications in RETRYING status whose next_retry_at has passed,
        across all workspaces - the "Queue" a retry-processing call drains."""

    @abstractmethod
    async def count_unread(self, workspace_id: uuid.UUID, recipient_user_id: uuid.UUID) -> int:
        """SYSTEM-channel notifications with read_at IS NULL, for a
        notification-bell unread badge."""

    @abstractmethod
    async def add(self, notification: Notification) -> None: ...

    @abstractmethod
    async def update(self, notification: Notification) -> None: ...
