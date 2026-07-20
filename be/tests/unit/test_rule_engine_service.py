import uuid

import pytest

from application.services.rule_engine_service import RuleEngineService
from domain.entities.policy import Policy
from domain.entities.policy_version import PolicyVersion
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError, GraphValidationError
from domain.services.graph_parser import parse_graph
from domain.value_objects.enums import Severity
from infrastructure.repositories.in_memory_dictionary_provider import InMemoryDictionaryProvider
from tests.fakes import (
    FakeAuditLogRepository,
    FakeBuilderRepository,
    FakePolicyRepository,
    FakePolicyVersionRepository,
)

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
OWNER_ID = uuid.uuid4()

VALID_GRAPH_JSON = {
    "nodes": [
        {"id": "t1", "type": "trigger", "position": {"x": 0, "y": 0}, "name": "T",
         "data": {"channel": "Email Outbound"}},
        {"id": "c1", "type": "condition", "position": {"x": 1, "y": 0}, "name": "C",
         "data": {"field": "content", "operator": "CONTAINS", "value": "ssn", "dataType": "STRING"}},
        {"id": "a1", "type": "action", "position": {"x": 2, "y": 0}, "name": "A",
         "data": {"actionKind": "BLOCK", "configuration": {}, "priority": 10}},
    ],
    "edges": [
        {"id": "e1", "source": "t1", "target": "c1"},
        {"id": "e2", "source": "c1", "target": "a1"},
    ],
    "viewport": {"x": 0, "y": 0, "zoom": 1},
}


@pytest.fixture
def policy() -> Policy:
    return Policy.create(WORKSPACE_ID, "DLP Policy", None, Severity.HIGH, OWNER_ID)


@pytest.fixture
def draft_version(policy) -> PolicyVersion:
    return PolicyVersion.create_draft(policy.id, 1, OWNER_ID)


@pytest.fixture
def service_ctx(policy, draft_version):
    policies = FakePolicyRepository([policy])
    versions = FakePolicyVersionRepository([draft_version])
    builders = FakeBuilderRepository()
    audit = FakeAuditLogRepository()
    dictionaries = InMemoryDictionaryProvider()
    service = RuleEngineService(policies, versions, builders, dictionaries, audit)
    return service, policies, versions, builders, audit


async def _seed_canvas(builders, draft_version):
    graph = parse_graph(VALID_GRAPH_JSON, policy_version_id=str(draft_version.id))
    await builders.save(graph)


async def test_simulate_reports_fired_actions(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    await _seed_canvas(builders, draft_version)

    report = await service.simulate(
        WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID,
        [{"channel": "Email Outbound", "content": "has ssn"}],
    )
    assert report.total_events == 1
    assert report.results[0].fired_actions[0].action_kind.value == "BLOCK"
    assert "SIMULATION_RUN" in audit.actions()


async def test_simulate_rejects_empty_event_list(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    await _seed_canvas(builders, draft_version)
    with pytest.raises(BusinessRuleViolationError):
        await service.simulate(WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID, [])


async def test_simulate_rejects_too_many_events(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    await _seed_canvas(builders, draft_version)
    events = [{"channel": "Email Outbound"} for _ in range(51)]
    with pytest.raises(BusinessRuleViolationError):
        await service.simulate(WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID, events)


async def test_simulate_raises_on_unsaved_canvas(service_ctx, policy, draft_version):
    service, *_ = service_ctx  # nothing saved -> empty graph -> fails MISSING_CONDITION/MISSING_ACTION
    with pytest.raises(GraphValidationError):
        await service.simulate(
            WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID, [{"channel": "Email"}]
        )


async def test_simulate_enforces_workspace_isolation(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    await _seed_canvas(builders, draft_version)
    with pytest.raises(EntityNotFoundError):
        await service.simulate(
            OTHER_WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID,
            [{"channel": "Email Outbound"}],
        )
