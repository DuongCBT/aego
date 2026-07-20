import uuid

import pytest

from application.services.policy_service import PolicyService
from domain.exceptions.errors import (
    BusinessRuleViolationError,
    DuplicateEntityError,
    EntityNotFoundError,
    InvalidStateTransitionError,
)
from domain.value_objects.enums import PolicyStatus, PolicyVersionStatus, Severity
from tests.fakes import FakeAuditLogRepository, FakePolicyRepository, FakePolicyVersionRepository

WORKSPACE_ID = uuid.uuid4()
OTHER_WORKSPACE_ID = uuid.uuid4()
OWNER_ID = uuid.uuid4()


@pytest.fixture
def service_ctx():
    policies = FakePolicyRepository()
    versions = FakePolicyVersionRepository()
    audit = FakeAuditLogRepository()
    return PolicyService(policies, versions, audit), policies, versions, audit


async def _create(service, name="DLP Email Policy", workspace_id=WORKSPACE_ID):
    return await service.create_policy(
        workspace_id=workspace_id,
        name=name,
        description="blocks sensitive data",
        severity=Severity.HIGH,
        owner_id=OWNER_ID,
    )


async def test_create_policy_seeds_draft_v1(service_ctx):
    service, policies, versions, audit = service_ctx
    policy = await _create(service)
    assert policy.status == PolicyStatus.DRAFT
    assert policy.current_version == 1

    created_versions = await service.list_versions(WORKSPACE_ID, policy.id)
    assert len(created_versions) == 1
    assert created_versions[0].version_number == 1
    assert created_versions[0].status == PolicyVersionStatus.DRAFT
    assert "POLICY_CREATED" in audit.actions()


async def test_create_policy_duplicate_name_rejected(service_ctx):
    service, *_ = service_ctx
    await _create(service)
    with pytest.raises(DuplicateEntityError):
        await _create(service)


async def test_get_policy_enforces_workspace_isolation(service_ctx):
    service, *_ = service_ctx
    policy = await _create(service)
    with pytest.raises(EntityNotFoundError):
        await service.get_policy(OTHER_WORKSPACE_ID, policy.id)


async def test_delete_draft_policy_soft_deletes(service_ctx):
    service, policies, _versions, audit = service_ctx
    policy = await _create(service)

    await service.delete_policy(WORKSPACE_ID, policy.id, OWNER_ID)

    assert policies.raw_get(policy.id).is_deleted()
    assert "POLICY_DELETED" in audit.actions()
    with pytest.raises(EntityNotFoundError):
        await service.get_policy(WORKSPACE_ID, policy.id)


async def test_delete_non_draft_policy_rejected(service_ctx):
    service, *_ = service_ctx
    policy = await _create(service)
    await service.submit_for_review(WORKSPACE_ID, policy.id, OWNER_ID)

    with pytest.raises(InvalidStateTransitionError):
        await service.delete_policy(WORKSPACE_ID, policy.id, OWNER_ID)


async def test_delete_policy_enforces_workspace_isolation(service_ctx):
    service, *_ = service_ctx
    policy = await _create(service)
    with pytest.raises(EntityNotFoundError):
        await service.delete_policy(OTHER_WORKSPACE_ID, policy.id, OWNER_ID)


async def test_clone_generates_unique_name_and_fresh_draft(service_ctx):
    service, policies, versions, audit = service_ctx
    source = await _create(service, name="Base Policy")
    clone1 = await service.clone_policy(WORKSPACE_ID, source.id, OWNER_ID)
    assert clone1.name == "Base Policy (Copy)"
    assert clone1.id != source.id
    assert clone1.status == PolicyStatus.DRAFT

    clone2 = await service.clone_policy(WORKSPACE_ID, source.id, OWNER_ID)
    assert clone2.name == "Base Policy (Copy 2)"
    assert "POLICY_CLONED" in audit.actions()

    # version history is NOT copied - clone gets its own fresh v1
    clone_versions = await service.list_versions(WORKSPACE_ID, clone1.id)
    assert len(clone_versions) == 1


async def test_clone_unknown_policy_raises(service_ctx):
    service, *_ = service_ctx
    with pytest.raises(EntityNotFoundError):
        await service.clone_policy(WORKSPACE_ID, uuid.uuid4(), OWNER_ID)


async def test_policy_status_and_version_status_are_independent(service_ctx):
    """Submitting/approving the Policy must NOT move the version, and
    vice versa — the two lifecycles are deliberately decoupled."""
    service, policies, versions, audit = service_ctx
    policy = await _create(service)

    policy = await service.submit_for_review(WORKSPACE_ID, policy.id, OWNER_ID)
    assert policy.status == PolicyStatus.IN_REVIEW
    draft = (await service.list_versions(WORKSPACE_ID, policy.id))[0]
    assert draft.status == PolicyVersionStatus.DRAFT  # unaffected

    policy = await service.approve(WORKSPACE_ID, policy.id, OWNER_ID)
    assert policy.status == PolicyStatus.APPROVED
    version = (await service.list_versions(WORKSPACE_ID, policy.id))[0]
    assert version.status == PolicyVersionStatus.DRAFT  # still unaffected
    assert "POLICY_SUBMITTED" in audit.actions()
    assert "POLICY_APPROVED" in audit.actions()


async def test_submit_approve_reject_version(service_ctx):
    service, policies, versions, audit = service_ctx
    policy = await _create(service)
    draft = (await service.list_versions(WORKSPACE_ID, policy.id))[0]

    version = await service.submit_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)
    assert version.status == PolicyVersionStatus.REVIEW
    assert "VERSION_SUBMITTED" in audit.actions()

    version = await service.reject_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)
    assert version.status == PolicyVersionStatus.DRAFT
    assert version.is_editable()
    assert "VERSION_REJECTED" in audit.actions()

    await service.submit_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)
    version = await service.approve_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)
    assert version.status == PolicyVersionStatus.APPROVED
    assert "VERSION_APPROVED" in audit.actions()


async def test_version_transition_rejects_invalid_state(service_ctx):
    service, *_ = service_ctx
    policy = await _create(service)
    draft = (await service.list_versions(WORKSPACE_ID, policy.id))[0]
    with pytest.raises(InvalidStateTransitionError):
        await service.approve_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)  # Draft, not Review


async def test_invalid_policy_transition_rejected(service_ctx):
    service, *_ = service_ctx
    policy = await _create(service)
    with pytest.raises(InvalidStateTransitionError):
        await service.activate(WORKSPACE_ID, policy.id, OWNER_ID)  # Draft -> Active is illegal


async def test_full_lifecycle_to_active_and_suspend(service_ctx):
    service, *_ = service_ctx
    policy = await _create(service)
    await service.submit_for_review(WORKSPACE_ID, policy.id, OWNER_ID)
    await service.approve(WORKSPACE_ID, policy.id, OWNER_ID)
    policy = await service.activate(WORKSPACE_ID, policy.id, OWNER_ID)
    assert policy.status == PolicyStatus.ACTIVE

    policy = await service.suspend(WORKSPACE_ID, policy.id, OWNER_ID)
    assert policy.status == PolicyStatus.SUSPENDED
    policy = await service.resume(WORKSPACE_ID, policy.id, OWNER_ID)
    assert policy.status == PolicyStatus.ACTIVE
    policy = await service.archive(WORKSPACE_ID, policy.id, OWNER_ID)
    assert policy.status == PolicyStatus.ARCHIVED


async def test_publish_requires_approved_version(service_ctx):
    service, *_ = service_ctx
    policy = await _create(service)
    draft = (await service.list_versions(WORKSPACE_ID, policy.id))[0]
    with pytest.raises(InvalidStateTransitionError):
        await service.publish_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)


async def test_publish_supersedes_previous_published_version(service_ctx):
    service, policies, versions, audit = service_ctx
    policy = await _create(service)

    # v1: Draft -> Review -> Approved -> Published
    v1 = (await service.list_versions(WORKSPACE_ID, policy.id))[0]
    await service.submit_version(WORKSPACE_ID, policy.id, v1.id, OWNER_ID)
    await service.approve_version(WORKSPACE_ID, policy.id, v1.id, OWNER_ID)
    v1_published = await service.publish_version(WORKSPACE_ID, policy.id, v1.id, OWNER_ID)
    assert v1_published.status == PolicyVersionStatus.PUBLISHED
    assert v1_published.published_at is not None

    policy = await service.get_policy(WORKSPACE_ID, policy.id)
    assert policy.current_version == 1

    # Rollback creates v2 as a new Draft, cloning v1's document references.
    # Policy is still sitting at Draft status throughout - proves the two
    # lifecycles really are independent, per the earlier design fix.
    v2 = await service.restore_version(WORKSPACE_ID, policy.id, v1.id, OWNER_ID)
    assert v2.version_number == 2
    assert v2.status == PolicyVersionStatus.DRAFT

    await service.submit_version(WORKSPACE_ID, policy.id, v2.id, OWNER_ID)
    await service.approve_version(WORKSPACE_ID, policy.id, v2.id, OWNER_ID)
    v2_published = await service.publish_version(WORKSPACE_ID, policy.id, v2.id, OWNER_ID)
    assert v2_published.status == PolicyVersionStatus.PUBLISHED

    # v1 was automatically archived - at most one Published version at a time
    v1_after = await service.get_version(WORKSPACE_ID, policy.id, v1.id)
    assert v1_after.status == PolicyVersionStatus.ARCHIVED

    policy = await service.get_policy(WORKSPACE_ID, policy.id)
    assert policy.current_version == 2
    assert "VERSION_PUBLISHED" in audit.actions()


async def test_restore_clones_document_references(service_ctx):
    service, policies, versions, audit = service_ctx
    policy = await _create(service)
    draft = (await service.list_versions(WORKSPACE_ID, policy.id))[0]
    draft.builder_document_id = "builder-doc-1"
    draft.policy_document_id = "policy-doc-1"
    await versions.update(draft)
    await service.submit_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)
    await service.approve_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)
    await service.publish_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)

    restored = await service.restore_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)
    assert restored.builder_document_id == "builder-doc-1"
    assert restored.policy_document_id == "policy-doc-1"
    assert restored.status == PolicyVersionStatus.DRAFT
    assert "VERSION_RESTORED" in audit.actions()

    # source version itself is untouched (history is immutable)
    source_after = await service.get_version(WORKSPACE_ID, policy.id, draft.id)
    assert source_after.status == PolicyVersionStatus.PUBLISHED


async def test_restore_blocked_when_draft_already_exists(service_ctx):
    service, *_ = service_ctx
    policy = await _create(service)
    draft = (await service.list_versions(WORKSPACE_ID, policy.id))[0]
    # A Draft (v1) already exists, so restoring should be refused.
    with pytest.raises(BusinessRuleViolationError):
        await service.restore_version(WORKSPACE_ID, policy.id, draft.id, OWNER_ID)


async def test_get_version_rejects_foreign_policy(service_ctx):
    service, *_ = service_ctx
    policy_a = await _create(service, name="Policy A")
    policy_b = await _create(service, name="Policy B")
    version_a = (await service.list_versions(WORKSPACE_ID, policy_a.id))[0]
    with pytest.raises(EntityNotFoundError):
        await service.get_version(WORKSPACE_ID, policy_b.id, version_a.id)
