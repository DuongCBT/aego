from domain.entities.notification import Notification, NotificationChannelConfig
from domain.exceptions.errors import NotificationDeliveryError
from domain.repositories.notification_sender import NotificationSender
from domain.value_objects.notification import NotificationChannel
from infrastructure.notifications.http_delivery import post_json


class SlackNotificationSender(NotificationSender):
    """Slack Incoming Webhook: POST {"text": "..."} to a workspace-configured
    URL (https://api.slack.com/messaging/webhooks)."""

    def __init__(self, timeout_seconds: float = 10.0) -> None:
        self._timeout_seconds = timeout_seconds

    @property
    def channel(self) -> NotificationChannel:
        return NotificationChannel.SLACK

    async def send(self, notification: Notification, config: NotificationChannelConfig | None) -> None:
        if config is None or not config.webhook_url:
            raise NotificationDeliveryError("No Slack webhook configured for this workspace")
        text = f"*{notification.subject}*\n{notification.body}" if notification.subject else notification.body
        await post_json(
            config.webhook_url, {"text": text}, headers=config.extra_headers,
            timeout_seconds=self._timeout_seconds,
        )
