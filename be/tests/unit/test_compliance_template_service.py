import uuid

import pytest

from application.services.compliance_template_service import ComplianceTemplateService
from application.services.policy_service import PolicyService
from domain.entities.compliance import ComplianceTemplate, TemplateRule
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.value_objects.builder import ActionKind, ConditionDataType, ConditionOperator, NodeType
from domain.value_objects.compliance import TemplateStatus
from domain.services.graph_validator import validate_graph
from tests.fakes import (
    FakeAuditLogRepository,
    FakeBuilderRepository,
    FakeComplianceTemplateRepository,
    FakePolicyRepository,
    FakePolicyVersionRepository,
)

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()


def _rule(template_id: uuid.UUID, name: str = "Block SSN") -> TemplateRule:
    return TemplateRule(
        id=uuid.uuid4(), template_id=template_id, name=name, field="content",
        operator=ConditionOperator.CONTAINS.value, value="ssn",
        data_type=ConditionDataType.SENSITIVE_DATA.value, action_kind=ActionKind.BLOCK.value,
        action_config={}, priority=100, display_order=0,
    )


@pytest.fixture
def service_ctx():
    templates = FakeComplianceTemplateRepository()
    builders = FakeBuilderRepository()
    versions = FakePolicyVersionRepository()
    policies = FakePolicyRepository()
    audit = FakeAuditLogRepository()
    policy_service = PolicyService(policies, versions, audit)
    service = ComplianceTemplateService(templates, builders, versions, audit, policy_service)
    return service, templates, builders, audit


async def test_apply_published_template_creates_draft_policy_with_builder_graph(service_ctx):
    service, templates, builders, audit = service_ctx
    template = ComplianceTemplate.create("PDPL Template", "Banking", "Baseline PDPL controls")
    template.publish()
    await templates.add(template)
    await templates.add_rule(_rule(template.id))

    policy, graph = await service.apply_template(WORKSPACE_ID, template.id, "PDPL Protection Policy", ACTOR_ID)

    assert policy.name == "PDPL Protection Policy"
    assert policy.workspace_id == WORKSPACE_ID
    assert len(graph.nodes) == 2  # one Condition + one Action
    assert graph.nodes_of_type(NodeType.CONDITION)[0].name == "Block SSN"
    assert validate_graph(graph).is_valid
    assert graph.document_id is not None
    assert "COMPLIANCE_TEMPLATE_APPLIED" in audit.actions()


async def test_apply_draft_template_is_rejected(service_ctx):
    service, templates, _builders, _audit = service_ctx
    template = ComplianceTemplate.create("Unfinished Template", None, None)
    await templates.add(template)

    with pytest.raises(BusinessRuleViolationError):
        await service.apply_template(WORKSPACE_ID, template.id, "New Policy", ACTOR_ID)


async def test_apply_unknown_template_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.apply_template(WORKSPACE_ID, uuid.uuid4(), "New Policy", ACTOR_ID)


async def test_apply_template_with_multiple_rules_creates_independent_pairs(service_ctx):
    service, templates, _builders, _audit = service_ctx
    template = ComplianceTemplate.create("Multi-rule Template", None, None)
    template.publish()
    await templates.add(template)
    await templates.add_rule(_rule(template.id, "Rule A"))
    await templates.add_rule(_rule(template.id, "Rule B"))

    _policy, graph = await service.apply_template(WORKSPACE_ID, template.id, "Multi Rule Policy", ACTOR_ID)

    assert len(graph.nodes_of_type(NodeType.CONDITION)) == 2
    assert len(graph.nodes_of_type(NodeType.ACTION)) == 2
    assert validate_graph(graph).is_valid


async def test_get_template_detail_returns_rules_and_covered_requirements(service_ctx):
    service, templates, _builders, _audit = service_ctx
    template = ComplianceTemplate.create("Detail Template", None, None)
    await templates.add(template)
    rule = _rule(template.id)
    await templates.add_rule(rule)
    article_id = uuid.uuid4()
    await templates.link_article(template.id, article_id)

    fetched_template, rules, covered_ids = await service.get_template_detail(template.id)

    assert fetched_template.id == template.id
    assert rules == [rule]
    assert covered_ids == [article_id]
