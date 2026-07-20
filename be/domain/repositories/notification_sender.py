from abc import ABC, abstractmethod

from domain.entities.notification import Notification, NotificationChannelConfig
from domain.value_objects.notification import NotificationChannel


class NotificationSender(ABC):
    """Port over channel delivery (Email/Teams/Slack/Webhook/System bullets)
    - the same 'swappable provider' pattern already used for ModelProvider/
    EmbeddingProvider/VirusScanner/OcrProvider elsewhere in this codebase.
    One concrete implementation per NotificationChannel, composed into a
    dict by application/services/notification_dispatch_service.py.

    Implementations raise domain.exceptions.errors.
    NotificationDeliveryTransientError for retryable failures (network,
    timeout, 5xx) and NotificationDeliveryError for permanent ones (4xx,
    invalid recipient, misconfigured channel) - never let a third-party
    SDK/library exception escape this boundary."""

    @property
    @abstractmethod
    def channel(self) -> NotificationChannel: ...

    @abstractmethod
    async def send(self, notification: Notification, config: NotificationChannelConfig | None) -> None:
        """config is None for EMAIL (system-wide SMTP) and SYSTEM (no
        external endpoint); required for TEAMS/SLACK/WEBHOOK."""
