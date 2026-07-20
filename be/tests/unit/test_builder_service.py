import uuid

import pytest

from application.services.builder_service import BuilderService
from domain.entities.policy import Policy
from domain.entities.policy_version import PolicyVersion
from domain.exceptions.errors import EntityNotFoundError, GraphValidationError, InvalidStateTransitionError
from domain.value_objects.enums import PolicyVersionStatus, Severity
from tests.fakes import (
    FakeAuditLogRepository,
    FakeBuilderRepository,
    FakePolicyRepository,
    FakePolicyVersionRepository,
)

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
OWNER_ID = uuid.uuid4()

VALID_GRAPH = {
    "nodes": [
        {"id": "t1", "type": "trigger", "position": {"x": 0, "y": 0}, "name": "T",
         "data": {"channel": "Email Outbound"}},
        {"id": "c1", "type": "condition", "position": {"x": 1, "y": 0}, "name": "C",
         "data": {"field": "content", "operator": "CONTAINS", "value": "ssn", "dataType": "STRING"}},
        {"id": "a1", "type": "action", "position": {"x": 2, "y": 0}, "name": "A",
         "data": {"actionKind": "BLOCK", "configuration": {}}},
    ],
    "edges": [
        {"id": "e1", "source": "t1", "target": "c1"},
        {"id": "e2", "source": "c1", "target": "a1"},
    ],
    "viewport": {"x": 0, "y": 0, "zoom": 1},
}

INVALID_GRAPH = {  # no Action node
    "nodes": [VALID_GRAPH["nodes"][0], VALID_GRAPH["nodes"][1]],
    "edges": [VALID_GRAPH["edges"][0]],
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
    service = BuilderService(policies, versions, builders, audit)
    return service, policies, versions, builders, audit


async def test_get_canvas_returns_empty_graph_when_nothing_saved(service_ctx, policy, draft_version):
    service, *_ = service_ctx
    graph = await service.get_canvas(WORKSPACE_ID, policy.id, draft_version.id)
    assert graph.nodes == []
    assert graph.edges == []


async def test_save_canvas_persists_and_links_document_id(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    graph = await service.save_canvas(WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID, VALID_GRAPH)
    assert len(graph.nodes) == 3
    assert graph.document_id is not None

    stored_version = await versions.get_by_id(draft_version.id)
    assert stored_version.builder_document_id == graph.document_id
    assert "BUILDER_SAVED" in audit.actions()

    reloaded = await service.get_canvas(WORKSPACE_ID, policy.id, draft_version.id)
    assert len(reloaded.nodes) == 3


async def test_save_canvas_rejects_invalid_graph_without_persisting(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    with pytest.raises(GraphValidationError) as exc_info:
        await service.save_canvas(WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID, INVALID_GRAPH)
    assert any("MISSING_ACTION" in issue for issue in exc_info.value.issues)
    assert await builders.get_by_policy_version(str(draft_version.id)) is None
    stored_version = await versions.get_by_id(draft_version.id)
    assert stored_version.builder_document_id is None  # untouched


async def test_save_canvas_blocked_on_non_draft_version(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    draft_version.status = PolicyVersionStatus.PUBLISHED
    await versions.update(draft_version)
    with pytest.raises(InvalidStateTransitionError):
        await service.save_canvas(WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID, VALID_GRAPH)


async def test_save_canvas_enforces_workspace_isolation(service_ctx, policy, draft_version):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.save_canvas(
            OTHER_WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID, VALID_GRAPH
        )


async def test_save_canvas_rejects_version_from_a_different_policy(service_ctx, policy, draft_version):
    service, policies, versions, *_ = service_ctx
    other_policy = Policy.create(WORKSPACE_ID, "Other Policy", None, Severity.LOW, OWNER_ID)
    await policies.add(other_policy)
    with pytest.raises(EntityNotFoundError):
        await service.get_canvas(WORKSPACE_ID, other_policy.id, draft_version.id)


async def test_validate_canvas_dry_run_does_not_persist(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    result = await service.validate_canvas(WORKSPACE_ID, policy.id, draft_version.id, VALID_GRAPH)
    assert result.is_valid
    assert await builders.get_by_policy_version(str(draft_version.id)) is None  # never saved

    bad_result = await service.validate_canvas(WORKSPACE_ID, policy.id, draft_version.id, INVALID_GRAPH)
    assert not bad_result.is_valid


async def test_preview_and_execution_graph_reflect_saved_canvas(service_ctx, policy, draft_version):
    service, *_ = service_ctx
    await service.save_canvas(WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID, VALID_GRAPH)

    preview = await service.preview(WORKSPACE_ID, policy.id, draft_version.id)
    assert preview.is_valid
    assert preview.node_count == 3

    execution_graph = await service.execution_graph(WORKSPACE_ID, policy.id, draft_version.id)
    assert execution_graph.execution_order == ["t1", "c1", "a1"]


async def test_execution_graph_raises_on_invalid_saved_canvas(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    # Bypass save_canvas's own validation to get an invalid graph into storage,
    # simulating data that predates a stricter validation rule.
    from domain.services.graph_parser import parse_graph

    graph = parse_graph(INVALID_GRAPH, policy_version_id=str(draft_version.id))
    await builders.save(graph)

    with pytest.raises(GraphValidationError):
        await service.execution_graph(WORKSPACE_ID, policy.id, draft_version.id)


async def test_export_then_import_round_trips_into_another_version(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    await service.save_canvas(WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID, VALID_GRAPH)
    exported = await service.export_json(WORKSPACE_ID, policy.id, draft_version.id)

    other_policy = Policy.create(WORKSPACE_ID, "Target Policy", None, Severity.LOW, OWNER_ID)
    other_version = PolicyVersion.create_draft(other_policy.id, 1, OWNER_ID)
    await policies.add(other_policy)
    await versions.add(other_version)

    imported = await service.import_json(
        WORKSPACE_ID, other_policy.id, other_version.id, OWNER_ID, exported
    )
    # The exported payload still carries the SOURCE policyVersionId; import
    # must retarget it to the new version, not trust the payload.
    assert imported.policy_version_id == str(other_version.id)
    assert len(imported.nodes) == 3
    assert "BUILDER_IMPORTED" in audit.actions()


async def test_submit_moves_version_to_review(service_ctx, policy, draft_version):
    service, policies, versions, builders, audit = service_ctx
    await service.save_canvas(WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID, VALID_GRAPH)
    await service.submit(WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID)

    stored_version = await versions.get_by_id(draft_version.id)
    assert stored_version.status == PolicyVersionStatus.REVIEW
    assert "VERSION_SUBMITTED" in audit.actions()


async def test_submit_rejects_when_nothing_valid_saved(service_ctx, policy, draft_version):
    service, *_ = service_ctx
    with pytest.raises(GraphValidationError):
        await service.submit(WORKSPACE_ID, policy.id, draft_version.id, OWNER_ID)  # empty canvas
