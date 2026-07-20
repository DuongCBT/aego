import uuid

import pytest

from application.services.notification_template_service import NotificationTemplateService
from domain.exceptions.errors import DuplicateEntityError, EntityNotFoundError
from domain.value_objects.notification import NotificationChannel
from tests.fakes import FakeAuditLogRepository, FakeNotificationTemplateRepository

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    templates = FakeNotificationTemplateRepository()
    audit = FakeAuditLogRepository()
    service = NotificationTemplateService(templates, audit)
    return service, templates, audit


async def test_create_template(service_ctx):
    service, templates, audit = service_ctx
    template = await service.create_template(
        WORKSPACE_ID, "POLICY_ACTIVATED", NotificationChannel.EMAIL, "Policy Activated",
        "Policy {{policyName}} is now active.", ACTOR_ID, subject_template="Policy Activated: {{policyName}}",
    )
    assert template.code == "POLICY_ACTIVATED"
    assert "NOTIFICATION_TEMPLATE_CREATED" in audit.actions()


async def test_create_duplicate_code_and_channel_raises(service_ctx):
    service, *_ = service_ctx
    await service.create_template(
        WORKSPACE_ID, "POLICY_ACTIVATED", NotificationChannel.EMAIL, "V1", "body", ACTOR_ID,
    )
    with pytest.raises(DuplicateEntityError):
        await service.create_template(
            WORKSPACE_ID, "POLICY_ACTIVATED", NotificationChannel.EMAIL, "V2", "body2", ACTOR_ID,
        )


async def test_same_code_different_channel_is_allowed(service_ctx):
    service, *_ = service_ctx
    await service.create_template(
        WORKSPACE_ID, "POLICY_ACTIVATED", NotificationChannel.EMAIL, "Email version", "body", ACTOR_ID,
    )
    slack_template = await service.create_template(
        WORKSPACE_ID, "POLICY_ACTIVATED", NotificationChannel.SLACK, "Slack version", "body", ACTOR_ID,
    )
    assert slack_template.channel == NotificationChannel.SLACK


async def test_update_template_content(service_ctx):
    service, *_ = service_ctx
    template = await service.create_template(
        WORKSPACE_ID, "CODE", NotificationChannel.EMAIL, "Name", "old body", ACTOR_ID,
    )
    updated = await service.update_template(
        WORKSPACE_ID, template.id, ACTOR_ID, body_template="new body",
    )
    assert updated.body_template == "new body"


async def test_deactivate_template(service_ctx):
    service, *_ = service_ctx
    template = await service.create_template(
        WORKSPACE_ID, "CODE", NotificationChannel.EMAIL, "Name", "body", ACTOR_ID,
    )
    deactivated = await service.deactivate_template(WORKSPACE_ID, template.id, ACTOR_ID)
    assert deactivated.is_active is False


async def test_get_template_from_another_workspace_raises(service_ctx):
    service, *_ = service_ctx
    template = await service.create_template(
        WORKSPACE_ID, "CODE", NotificationChannel.EMAIL, "Name", "body", ACTOR_ID,
    )
    with pytest.raises(EntityNotFoundError):
        await service.get_template(uuid.uuid4(), template.id)


async def test_list_templates_filtered_by_channel(service_ctx):
    service, *_ = service_ctx
    await service.create_template(WORKSPACE_ID, "A", NotificationChannel.EMAIL, "A", "body", ACTOR_ID)
    await service.create_template(WORKSPACE_ID, "B", NotificationChannel.SLACK, "B", "body", ACTOR_ID)

    items, total = await service.list_templates(WORKSPACE_ID, channel=NotificationChannel.SLACK)

    assert total == 1
    assert items[0].code == "B"
