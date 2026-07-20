from domain.entities.notification import Notification, NotificationChannelConfig
from domain.repositories.notification_sender import NotificationSender
from domain.value_objects.notification import NotificationChannel


class SystemNotificationSender(NotificationSender):
    """In-app notification: the queued row itself IS the delivery (the
    frontend fetches it via GET /notifications) - no external call, so
    sending can never fail here."""

    @property
    def channel(self) -> NotificationChannel:
        return NotificationChannel.SYSTEM

    async def send(self, notification: Notification, config: NotificationChannelConfig | None) -> None:
        return
