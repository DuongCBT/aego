import uuid

import pytest

from application.services.masking_rule_service import MaskingRuleService
from domain.exceptions.errors import EntityNotFoundError
from tests.fakes import FakeAuditLogRepository, FakeMaskingRuleRepository

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    rules = FakeMaskingRuleRepository()
    audit = FakeAuditLogRepository()
    service = MaskingRuleService(rules, audit)
    return service, rules, audit


async def test_create_rule_persists_and_audits(service_ctx):
    service, rules, audit = service_ctx
    rule = await service.create_rule(
        WORKSPACE_ID, "Credit Card", "CREDIT_CARD", r"\d{16}", "****", ACTOR_ID,
    )
    assert await rules.get_by_id(rule.id) is not None
    assert "MASKING_RULE_CREATED" in audit.actions()


async def test_list_rules_scoped_to_workspace(service_ctx):
    service, *_ = service_ctx
    await service.create_rule(WORKSPACE_ID, "A", "CREDIT_CARD", "p", "r", ACTOR_ID)
    await service.create_rule(OTHER_WORKSPACE_ID, "B", "SSN", "p", "r", ACTOR_ID)

    items = await service.list_rules(WORKSPACE_ID)

    assert len(items) == 1
    assert items[0].name == "A"


async def test_update_rule(service_ctx):
    service, *_ = service_ctx
    rule = await service.create_rule(WORKSPACE_ID, "Credit Card", "CREDIT_CARD", "p", "r", ACTOR_ID)

    updated = await service.update_rule(WORKSPACE_ID, rule.id, ACTOR_ID, name="New Name", is_enabled=False)

    assert updated.name == "New Name"
    assert updated.is_enabled is False


async def test_update_rule_from_another_workspace_raises(service_ctx):
    service, *_ = service_ctx
    rule = await service.create_rule(WORKSPACE_ID, "Credit Card", "CREDIT_CARD", "p", "r", ACTOR_ID)

    with pytest.raises(EntityNotFoundError):
        await service.update_rule(OTHER_WORKSPACE_ID, rule.id, ACTOR_ID, name="Hijack")


async def test_delete_rule(service_ctx):
    service, rules, audit = service_ctx
    rule = await service.create_rule(WORKSPACE_ID, "Credit Card", "CREDIT_CARD", "p", "r", ACTOR_ID)

    await service.delete_rule(WORKSPACE_ID, rule.id, ACTOR_ID)

    assert await rules.get_by_id(rule.id) is None
    assert "MASKING_RULE_DELETED" in audit.actions()


async def test_delete_unknown_rule_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.delete_rule(WORKSPACE_ID, uuid.uuid4(), ACTOR_ID)
