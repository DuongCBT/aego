from domain.entities.notification import Notification, NotificationChannelConfig
from domain.exceptions.errors import NotificationDeliveryError
from domain.repositories.notification_sender import NotificationSender
from domain.value_objects.notification import NotificationChannel
from infrastructure.notifications.http_delivery import post_json


class WebhookNotificationSender(NotificationSender):
    """Generic outbound webhook: POSTs a structured JSON payload the
    receiving system parses itself (no vendor-specific envelope like Slack/
    Teams have) - for arbitrary third-party integrations."""

    def __init__(self, timeout_seconds: float = 10.0) -> None:
        self._timeout_seconds = timeout_seconds

    @property
    def channel(self) -> NotificationChannel:
        return NotificationChannel.WEBHOOK

    async def send(self, notification: Notification, config: NotificationChannelConfig | None) -> None:
        if config is None or not config.webhook_url:
            raise NotificationDeliveryError("No webhook endpoint configured for this workspace")
        payload = {
            "event": notification.template_code,
            "subject": notification.subject,
            "body": notification.body,
            "variables": notification.variables,
        }
        await post_json(
            config.webhook_url, payload, headers=config.extra_headers,
            timeout_seconds=self._timeout_seconds,
        )
