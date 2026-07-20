from domain.entities.notification import Notification, NotificationChannelConfig
from domain.exceptions.errors import NotificationDeliveryError
from domain.repositories.notification_sender import NotificationSender
from domain.value_objects.notification import NotificationChannel
from infrastructure.notifications.http_delivery import post_json


class TeamsNotificationSender(NotificationSender):
    """Microsoft Teams Incoming Webhook: POST an Office 365 Connector
    MessageCard payload - the simplest widely-supported format; Adaptive
    Cards are the modern replacement but require more ceremony for the
    same plain subject+body content this module sends."""

    def __init__(self, timeout_seconds: float = 10.0) -> None:
        self._timeout_seconds = timeout_seconds

    @property
    def channel(self) -> NotificationChannel:
        return NotificationChannel.TEAMS

    async def send(self, notification: Notification, config: NotificationChannelConfig | None) -> None:
        if config is None or not config.webhook_url:
            raise NotificationDeliveryError("No Teams webhook configured for this workspace")
        payload = {
            "@type": "MessageCard",
            "@context": "http://schema.org/extensions",
            "summary": notification.subject or "AEGO Notification",
            "title": notification.subject or "AEGO Notification",
            "text": notification.body,
        }
        await post_json(
            config.webhook_url, payload, headers=config.extra_headers,
            timeout_seconds=self._timeout_seconds,
        )
