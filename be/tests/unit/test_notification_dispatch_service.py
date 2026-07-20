import uuid

import pytest

from application.services.notification_dispatch_service import NotificationDispatchService
from domain.entities.notification import Notification
from domain.exceptions.errors import NotificationDeliveryError, NotificationDeliveryTransientError
from domain.value_objects.notification import NotificationChannel
from tests.fakes import FakeNotificationSender

WORKSPACE_ID = uuid.uuid4()


def _notification() -> Notification:
    return Notification.create(WORKSPACE_ID, NotificationChannel.SLACK, "#general", "hello")


async def test_dispatch_succeeds_on_first_attempt():
    sender = FakeNotificationSender(NotificationChannel.SLACK)
    service = NotificationDispatchService({NotificationChannel.SLACK: sender}, immediate_retry_attempts=3)

    notification = _notification()
    await service.dispatch(notification, None)

    assert sender.sent == [notification]


async def test_dispatch_retries_transient_failure_then_succeeds():
    calls = 0

    class FlakySender(FakeNotificationSender):
        async def send(self, notification, config):
            nonlocal calls
            calls += 1
            if calls < 2:
                raise NotificationDeliveryTransientError("timeout")
            self.sent.append(notification)

    sender = FlakySender(NotificationChannel.SLACK)
    service = NotificationDispatchService(
        {NotificationChannel.SLACK: sender}, immediate_retry_attempts=3,
        immediate_retry_base_delay_seconds=0,
    )

    notification = _notification()
    await service.dispatch(notification, None)

    assert sender.sent == [notification]


async def test_dispatch_exhausts_immediate_retries_and_raises():
    sender = FakeNotificationSender(
        NotificationChannel.SLACK, error_factory=lambda: NotificationDeliveryTransientError("down")
    )
    service = NotificationDispatchService(
        {NotificationChannel.SLACK: sender}, immediate_retry_attempts=2,
        immediate_retry_base_delay_seconds=0,
    )

    with pytest.raises(NotificationDeliveryTransientError):
        await service.dispatch(_notification(), None)


async def test_dispatch_permanent_error_is_not_retried():
    sender = FakeNotificationSender(
        NotificationChannel.SLACK, error_factory=lambda: NotificationDeliveryError("bad webhook")
    )
    service = NotificationDispatchService({NotificationChannel.SLACK: sender}, immediate_retry_attempts=3)

    with pytest.raises(NotificationDeliveryError):
        await service.dispatch(_notification(), None)


async def test_dispatch_unknown_channel_raises_value_error():
    service = NotificationDispatchService({}, immediate_retry_attempts=1)
    with pytest.raises(ValueError):
        await service.dispatch(_notification(), None)
