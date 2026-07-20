import asyncio

from domain.entities.notification import Notification, NotificationChannelConfig
from domain.exceptions.errors import NotificationDeliveryTransientError
from domain.repositories.notification_sender import NotificationSender
from domain.value_objects.notification import NotificationChannel


class NotificationDispatchService:
    """Resolves the right NotificationSender for a channel and wraps the
    actual send in a small immediate in-process retry loop - the fast half
    of the Retry bullet, distinct from NotificationQueueService's persisted
    RETRYING/next_retry_at state (the delayed half, for failures that
    survive every immediate attempt)."""

    def __init__(
        self,
        senders: dict[NotificationChannel, NotificationSender],
        *,
        immediate_retry_attempts: int,
        immediate_retry_base_delay_seconds: float = 1.0,
    ) -> None:
        self._senders = senders
        self._immediate_retry_attempts = max(immediate_retry_attempts, 1)
        self._immediate_retry_base_delay_seconds = immediate_retry_base_delay_seconds

    async def dispatch(self, notification: Notification, config: NotificationChannelConfig | None) -> None:
        sender = self._senders.get(notification.channel)
        if sender is None:
            raise ValueError(f"No sender registered for channel {notification.channel.value}")

        last_error: NotificationDeliveryTransientError | None = None
        for attempt in range(self._immediate_retry_attempts):
            try:
                await sender.send(notification, config)
                return
            except NotificationDeliveryTransientError as exc:
                last_error = exc
                if attempt < self._immediate_retry_attempts - 1:
                    await asyncio.sleep(self._immediate_retry_base_delay_seconds * (2**attempt))
        assert last_error is not None  # loop always executes >=1 time
        raise last_error
