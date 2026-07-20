import uuid
from datetime import datetime, timedelta, timezone

import pytest

from domain.entities.notification import Notification
from domain.exceptions.errors import InvalidStateTransitionError
from domain.value_objects.notification import NotificationChannel, NotificationStatus

WORKSPACE_ID = uuid.uuid4()


def _notification(**overrides) -> Notification:
    notification = Notification.create(
        WORKSPACE_ID, NotificationChannel.EMAIL, "user@example.com", "Hello", max_retries=2,
    )
    for key, value in overrides.items():
        setattr(notification, key, value)
    return notification


def test_create_starts_pending():
    notification = _notification()
    assert notification.status == NotificationStatus.PENDING
    assert notification.retry_count == 0


def test_mark_sending_from_pending():
    notification = _notification()
    notification.mark_sending()
    assert notification.status == NotificationStatus.SENDING


def test_mark_sending_from_retrying():
    notification = _notification(status=NotificationStatus.RETRYING)
    notification.mark_sending()
    assert notification.status == NotificationStatus.SENDING


def test_mark_sending_from_sent_raises():
    notification = _notification(status=NotificationStatus.SENT)
    with pytest.raises(InvalidStateTransitionError):
        notification.mark_sending()


def test_mark_sent_sets_sent_at_and_clears_error():
    notification = _notification(status=NotificationStatus.SENDING, last_error="old error")
    notification.mark_sent()
    assert notification.status == NotificationStatus.SENT
    assert notification.sent_at is not None
    assert notification.last_error is None


def test_mark_failed_permanent_error_goes_straight_to_failed():
    notification = _notification(status=NotificationStatus.SENDING)
    notification.mark_failed("bad recipient", retryable=False, base_delay_seconds=60.0)
    assert notification.status == NotificationStatus.FAILED
    assert notification.retry_count == 0
    assert notification.next_retry_at is None


def test_mark_failed_retryable_error_schedules_retry():
    notification = _notification(status=NotificationStatus.SENDING)
    notification.mark_failed("timeout", retryable=True, base_delay_seconds=60.0)
    assert notification.status == NotificationStatus.RETRYING
    assert notification.retry_count == 1
    assert notification.next_retry_at is not None


def test_mark_failed_retryable_error_exhausted_retries_goes_to_failed():
    notification = _notification(status=NotificationStatus.SENDING, retry_count=2, max_retries=2)
    notification.mark_failed("timeout", retryable=True, base_delay_seconds=60.0)
    assert notification.status == NotificationStatus.FAILED
    assert notification.retry_count == 2  # not incremented past the budget


def test_reset_for_manual_retry_from_failed():
    notification = _notification(status=NotificationStatus.FAILED)
    notification.reset_for_manual_retry()
    assert notification.status == NotificationStatus.RETRYING


def test_reset_for_manual_retry_from_sent_raises():
    notification = _notification(status=NotificationStatus.SENT)
    with pytest.raises(InvalidStateTransitionError):
        notification.reset_for_manual_retry()


def test_cancel_from_pending():
    notification = _notification()
    notification.cancel()
    assert notification.status == NotificationStatus.CANCELLED


def test_cancel_from_sending_raises():
    notification = _notification(status=NotificationStatus.SENDING)
    with pytest.raises(InvalidStateTransitionError):
        notification.cancel()


def test_mark_read_sets_read_at():
    notification = _notification()
    assert notification.read_at is None
    notification.mark_read()
    assert notification.read_at is not None


def test_is_due_for_retry():
    now = datetime.now(timezone.utc)
    notification = _notification(status=NotificationStatus.RETRYING, next_retry_at=now - timedelta(seconds=1))
    assert notification.is_due_for_retry(now) is True

    future_notification = _notification(status=NotificationStatus.RETRYING, next_retry_at=now + timedelta(minutes=5))
    assert future_notification.is_due_for_retry(now) is False


def test_is_terminal():
    assert _notification(status=NotificationStatus.SENT).is_terminal() is True
    assert _notification(status=NotificationStatus.CANCELLED).is_terminal() is True
    assert _notification(status=NotificationStatus.PENDING).is_terminal() is False
    assert _notification(status=NotificationStatus.RETRYING).is_terminal() is False
