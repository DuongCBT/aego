import uuid

import pytest

from application.services.notification_channel_config_service import NotificationChannelConfigService
from domain.exceptions.errors import EntityNotFoundError
from domain.value_objects.notification import NotificationChannel
from tests.fakes import FakeAuditLogRepository, FakeNotificationChannelConfigRepository

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    configs = FakeNotificationChannelConfigRepository()
    audit = FakeAuditLogRepository()
    service = NotificationChannelConfigService(configs, audit)
    return service, configs, audit


async def test_configure_channel_creates_new_config(service_ctx):
    service, configs, audit = service_ctx
    config = await service.configure_channel(
        WORKSPACE_ID, NotificationChannel.SLACK, "https://hooks.slack.com/services/xyz", ACTOR_ID,
    )
    assert config.channel == NotificationChannel.SLACK
    assert "NOTIFICATION_CHANNEL_CONFIG_CREATED" in audit.actions()


async def test_configure_channel_twice_updates_existing(service_ctx):
    service, configs, audit = service_ctx
    first = await service.configure_channel(
        WORKSPACE_ID, NotificationChannel.SLACK, "https://hooks.slack.com/old", ACTOR_ID,
    )
    second = await service.configure_channel(
        WORKSPACE_ID, NotificationChannel.SLACK, "https://hooks.slack.com/new", ACTOR_ID,
    )
    assert first.id == second.id
    assert second.webhook_url == "https://hooks.slack.com/new"
    assert "NOTIFICATION_CHANNEL_CONFIG_UPDATED" in audit.actions()

    all_configs = await configs.list_by_workspace(WORKSPACE_ID)
    assert len(all_configs) == 1


async def test_configure_email_channel_raises_value_error(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(ValueError):
        await service.configure_channel(WORKSPACE_ID, NotificationChannel.EMAIL, "irrelevant", ACTOR_ID)


async def test_configure_system_channel_raises_value_error(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(ValueError):
        await service.configure_channel(WORKSPACE_ID, NotificationChannel.SYSTEM, "irrelevant", ACTOR_ID)


async def test_deactivate_channel(service_ctx):
    service, *_ = service_ctx
    await service.configure_channel(WORKSPACE_ID, NotificationChannel.TEAMS, "https://outlook.office.com/webhook/xyz", ACTOR_ID)

    deactivated = await service.deactivate_channel(WORKSPACE_ID, NotificationChannel.TEAMS, ACTOR_ID)

    assert deactivated.is_active is False


async def test_deactivate_unconfigured_channel_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.deactivate_channel(WORKSPACE_ID, NotificationChannel.WEBHOOK, ACTOR_ID)


async def test_list_channel_configs_scoped_to_workspace(service_ctx):
    service, *_ = service_ctx
    await service.configure_channel(WORKSPACE_ID, NotificationChannel.SLACK, "https://hooks.slack.com/a", ACTOR_ID)
    await service.configure_channel(uuid.uuid4(), NotificationChannel.SLACK, "https://hooks.slack.com/b", ACTOR_ID)

    configs = await service.list_channel_configs(WORKSPACE_ID)

    assert len(configs) == 1
