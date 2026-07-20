import uuid
from datetime import datetime, timedelta, timezone

import pytest

from application.services.notification_dispatch_service import NotificationDispatchService
from application.services.notification_queue_service import NotificationQueueService
from domain.entities.notification import NotificationChannelConfig, NotificationTemplate
from domain.exceptions.errors import (
    EntityNotFoundError,
    NotificationDeliveryError,
    NotificationDeliveryTransientError,
    NotificationTemplateRenderError,
)
from domain.value_objects.notification import NotificationChannel, NotificationStatus
from tests.fakes import (
    FakeAuditLogRepository,
    FakeNotificationChannelConfigRepository,
    FakeNotificationRepository,
    FakeNotificationSender,
    FakeNotificationTemplateRepository,
)

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()
USER_ID = uuid.uuid4()


def _build_service(sender: FakeNotificationSender, *, channel=NotificationChannel.SLACK):
    notifications = FakeNotificationRepository()
    templates = FakeNotificationTemplateRepository()
    configs = FakeNotificationChannelConfigRepository()
    audit = FakeAuditLogRepository()
    dispatch = NotificationDispatchService(
        {channel: sender}, immediate_retry_attempts=1, immediate_retry_base_delay_seconds=0,
    )
    service = NotificationQueueService(
        notifications, templates, configs, dispatch, audit, retry_base_delay_seconds=60.0,
    )
    return service, notifications, templates, configs, audit


async def test_enqueue_with_raw_body_persists_pending():
    sender = FakeNotificationSender(NotificationChannel.SLACK)
    service, notifications, *_ = _build_service(sender)

    notification = await service.enqueue(
        WORKSPACE_ID, NotificationChannel.SLACK, "#general", ACTOR_ID, body="Hello team",
    )

    assert notification.status == NotificationStatus.PENDING
    assert notification.body == "Hello team"


async def test_enqueue_without_template_or_body_raises():
    sender = FakeNotificationSender(NotificationChannel.SLACK)
    service, *_ = _build_service(sender)
    with pytest.raises(ValueError):
        await service.enqueue(WORKSPACE_ID, NotificationChannel.SLACK, "#general", ACTOR_ID)


async def test_enqueue_with_template_renders_subject_and_body():
    sender = FakeNotificationSender(NotificationChannel.EMAIL)
    service, notifications, templates, *_ = _build_service(sender, channel=NotificationChannel.EMAIL)
    template = NotificationTemplate.create(
        WORKSPACE_ID, "WELCOME", NotificationChannel.EMAIL, "Welcome Email",
        "Hi {{name}}, welcome!", subject_template="Welcome, {{name}}",
    )
    await templates.add(template)

    notification = await service.enqueue(
        WORKSPACE_ID, NotificationChannel.EMAIL, "alice@example.com", ACTOR_ID,
        template_code="WELCOME", variables={"name": "Alice"},
    )

    assert notification.subject == "Welcome, Alice"
    assert notification.body == "Hi Alice, welcome!"


async def test_enqueue_with_unknown_template_code_raises():
    sender = FakeNotificationSender(NotificationChannel.EMAIL)
    service, *_ = _build_service(sender, channel=NotificationChannel.EMAIL)
    with pytest.raises(EntityNotFoundError):
        await service.enqueue(
            WORKSPACE_ID, NotificationChannel.EMAIL, "alice@example.com", ACTOR_ID,
            template_code="NO_SUCH_TEMPLATE",
        )


async def test_enqueue_with_template_missing_variable_raises():
    sender = FakeNotificationSender(NotificationChannel.EMAIL)
    service, notifications, templates, *_ = _build_service(sender, channel=NotificationChannel.EMAIL)
    template = NotificationTemplate.create(
        WORKSPACE_ID, "WELCOME", NotificationChannel.EMAIL, "Welcome Email", "Hi {{name}}!",
    )
    await templates.add(template)

    with pytest.raises(NotificationTemplateRenderError):
        await service.enqueue(
            WORKSPACE_ID, NotificationChannel.EMAIL, "alice@example.com", ACTOR_ID,
            template_code="WELCOME", variables={},
        )


async def test_send_success_marks_sent():
    sender = FakeNotificationSender(NotificationChannel.SLACK)
    service, notifications, _templates, configs, audit = _build_service(sender)
    await configs.add(NotificationChannelConfig.create(WORKSPACE_ID, NotificationChannel.SLACK, "https://hooks.slack/xyz"))
    notification = await service.enqueue(WORKSPACE_ID, NotificationChannel.SLACK, "#general", ACTOR_ID, body="hi")

    result = await service.send(notification.id, ACTOR_ID)

    assert result.status == NotificationStatus.SENT
    assert result.sent_at is not None
    assert "NOTIFICATION_SENT" in audit.actions()
    assert sender.sent == [result]


async def test_send_transient_failure_schedules_retry():
    sender = FakeNotificationSender(
        NotificationChannel.SLACK, error_factory=lambda: NotificationDeliveryTransientError("timeout")
    )
    service, notifications, _templates, configs, audit = _build_service(sender)
    await configs.add(NotificationChannelConfig.create(WORKSPACE_ID, NotificationChannel.SLACK, "https://hooks.slack/xyz"))
    notification = await service.enqueue(WORKSPACE_ID, NotificationChannel.SLACK, "#general", ACTOR_ID, body="hi")

    result = await service.send(notification.id, ACTOR_ID)

    assert result.status == NotificationStatus.RETRYING
    assert result.retry_count == 1
    assert result.next_retry_at is not None
    assert "NOTIFICATION_RETRY_SCHEDULED" in audit.actions()


async def test_send_permanent_failure_marks_failed_immediately():
    sender = FakeNotificationSender(
        NotificationChannel.SLACK, error_factory=lambda: NotificationDeliveryError("bad webhook")
    )
    service, notifications, _templates, configs, audit = _build_service(sender)
    await configs.add(NotificationChannelConfig.create(WORKSPACE_ID, NotificationChannel.SLACK, "https://hooks.slack/xyz"))
    notification = await service.enqueue(WORKSPACE_ID, NotificationChannel.SLACK, "#general", ACTOR_ID, body="hi")

    result = await service.send(notification.id, ACTOR_ID)

    assert result.status == NotificationStatus.FAILED
    assert result.retry_count == 0
    assert "NOTIFICATION_FAILED" in audit.actions()


async def test_send_unknown_notification_returns_none():
    sender = FakeNotificationSender(NotificationChannel.SLACK)
    service, *_ = _build_service(sender)
    result = await service.send(uuid.uuid4(), ACTOR_ID)
    assert result is None


async def test_process_due_retries_only_processes_due_ones():
    sender = FakeNotificationSender(NotificationChannel.SLACK)
    service, notifications, _templates, configs, _audit = _build_service(sender)
    await configs.add(NotificationChannelConfig.create(WORKSPACE_ID, NotificationChannel.SLACK, "https://hooks.slack/xyz"))

    due = await service.enqueue(WORKSPACE_ID, NotificationChannel.SLACK, "#general", ACTOR_ID, body="due")
    due.status = NotificationStatus.RETRYING
    due.next_retry_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    await notifications.update(due)

    not_due = await service.enqueue(WORKSPACE_ID, NotificationChannel.SLACK, "#general", ACTOR_ID, body="not due yet")
    not_due.status = NotificationStatus.RETRYING
    not_due.next_retry_at = datetime.now(timezone.utc) + timedelta(minutes=5)
    await notifications.update(not_due)

    processed = await service.process_due_retries(ACTOR_ID)

    assert processed == 1
    refreshed_due = await notifications.get_by_id(due.id)
    refreshed_not_due = await notifications.get_by_id(not_due.id)
    assert refreshed_due.status == NotificationStatus.SENT
    assert refreshed_not_due.status == NotificationStatus.RETRYING


async def test_retry_now_forces_retry_from_failed():
    sender = FakeNotificationSender(NotificationChannel.SLACK)
    service, notifications, _templates, configs, _audit = _build_service(sender)
    await configs.add(NotificationChannelConfig.create(WORKSPACE_ID, NotificationChannel.SLACK, "https://hooks.slack/xyz"))
    notification = await service.enqueue(WORKSPACE_ID, NotificationChannel.SLACK, "#general", ACTOR_ID, body="hi")
    notification.status = NotificationStatus.FAILED
    await notifications.update(notification)

    result = await service.retry_now(WORKSPACE_ID, notification.id, ACTOR_ID)

    assert result.status == NotificationStatus.SENT


async def test_retry_now_for_unknown_notification_raises():
    sender = FakeNotificationSender(NotificationChannel.SLACK)
    service, *_ = _build_service(sender)
    with pytest.raises(EntityNotFoundError):
        await service.retry_now(WORKSPACE_ID, uuid.uuid4(), ACTOR_ID)


async def test_mark_read_only_for_system_channel_and_owner():
    sender = FakeNotificationSender(NotificationChannel.SYSTEM)
    service, notifications, *_ = _build_service(sender, channel=NotificationChannel.SYSTEM)
    notification = await service.enqueue(
        WORKSPACE_ID, NotificationChannel.SYSTEM, str(USER_ID), ACTOR_ID, body="You have a new task",
        recipient_user_id=USER_ID,
    )

    result = await service.mark_read(WORKSPACE_ID, notification.id, USER_ID)
    assert result.read_at is not None

    with pytest.raises(EntityNotFoundError):
        await service.mark_read(WORKSPACE_ID, notification.id, uuid.uuid4())


async def test_unread_count():
    sender = FakeNotificationSender(NotificationChannel.SYSTEM)
    service, *_ = _build_service(sender, channel=NotificationChannel.SYSTEM)
    await service.enqueue(
        WORKSPACE_ID, NotificationChannel.SYSTEM, str(USER_ID), ACTOR_ID, body="one",
        recipient_user_id=USER_ID,
    )
    await service.enqueue(
        WORKSPACE_ID, NotificationChannel.SYSTEM, str(USER_ID), ACTOR_ID, body="two",
        recipient_user_id=USER_ID,
    )

    count = await service.unread_count(WORKSPACE_ID, USER_ID)
    assert count == 2


async def test_get_notification_scoped_to_workspace():
    sender = FakeNotificationSender(NotificationChannel.SLACK)
    service, *_ = _build_service(sender)
    notification = await service.enqueue(WORKSPACE_ID, NotificationChannel.SLACK, "#general", ACTOR_ID, body="hi")

    with pytest.raises(EntityNotFoundError):
        await service.get_notification(OTHER_WORKSPACE_ID, notification.id)
