import uuid
from datetime import datetime, timezone

import pytest

from application.services.compliance_mapping_service import ComplianceMappingService
from domain.entities.compliance import ComplianceArticle, ComplianceFramework
from domain.entities.policy import Policy
from domain.entities.policy_version import PolicyVersion
from domain.exceptions.errors import EntityNotFoundError
from domain.value_objects.compliance import ComplianceStatus
from domain.value_objects.enums import Severity
from tests.fakes import (
    FakeAuditLogRepository,
    FakeComplianceArticleRepository,
    FakeComplianceFrameworkRepository,
    FakePolicyComplianceRepository,
    FakePolicyRepository,
    FakePolicyVersionRepository,
)

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()
_NOW = datetime.now(timezone.utc)


@pytest.fixture
def scenario():
    framework = ComplianceFramework(
        id=uuid.uuid4(), code="PDPL_VN", name="Vietnam PDPL", country="VN", version="2023",
        effective_date=None, description=None, source_url=None, created_at=_NOW, updated_at=_NOW,
    )
    article = ComplianceArticle(
        id=uuid.uuid4(), framework_id=framework.id, article_number="Art. 18",
        title="Personal Data Classification", description=None, priority=Severity.HIGH,
        category=None, keywords=[], created_at=_NOW, updated_at=_NOW,
    )
    policies = FakePolicyRepository()
    versions = FakePolicyVersionRepository()
    mappings = FakePolicyComplianceRepository(policies, versions)
    audit = FakeAuditLogRepository()

    policy = Policy.create(WORKSPACE_ID, "DLP Policy", None, Severity.MEDIUM, ACTOR_ID)
    version = PolicyVersion.create_draft(policy.id, 1, ACTOR_ID)

    service = ComplianceMappingService(
        mapping_repository=mappings,
        article_repository=FakeComplianceArticleRepository([article]),
        framework_repository=FakeComplianceFrameworkRepository([framework]),
        policy_repository=policies,
        policy_version_repository=versions,
        audit_log_repository=audit,
    )
    return {
        "service": service, "policies": policies, "versions": versions, "policy": policy,
        "version": version, "article": article, "framework": framework, "audit": audit,
    }


async def test_record_mapping_persists_and_audits(scenario):
    await scenario["policies"].add(scenario["policy"])
    await scenario["versions"].add(scenario["version"])

    mapping = await scenario["service"].record_mapping(
        WORKSPACE_ID, scenario["policy"].id, scenario["version"].id, scenario["article"].id,
        ComplianceStatus.COMPLIANT, ACTOR_ID, recommendation="Looks good",
    )

    assert mapping.status == ComplianceStatus.COMPLIANT
    assert "COMPLIANCE_MAPPING_RECORDED" in scenario["audit"].actions()


async def test_record_mapping_for_unknown_policy_raises(scenario):
    with pytest.raises(EntityNotFoundError):
        await scenario["service"].record_mapping(
            WORKSPACE_ID, uuid.uuid4(), scenario["version"].id, scenario["article"].id,
            ComplianceStatus.COMPLIANT, ACTOR_ID,
        )


async def test_record_mapping_for_version_of_another_policy_raises(scenario):
    await scenario["policies"].add(scenario["policy"])
    other_version = PolicyVersion.create_draft(uuid.uuid4(), 1, ACTOR_ID)
    await scenario["versions"].add(other_version)

    with pytest.raises(EntityNotFoundError):
        await scenario["service"].record_mapping(
            WORKSPACE_ID, scenario["policy"].id, other_version.id, scenario["article"].id,
            ComplianceStatus.COMPLIANT, ACTOR_ID,
        )


async def test_get_policy_traceability_joins_article_and_framework(scenario):
    await scenario["policies"].add(scenario["policy"])
    await scenario["versions"].add(scenario["version"])
    await scenario["service"].record_mapping(
        WORKSPACE_ID, scenario["policy"].id, scenario["version"].id, scenario["article"].id,
        ComplianceStatus.COMPLIANT, ACTOR_ID,
    )

    entries = await scenario["service"].get_policy_traceability(WORKSPACE_ID, scenario["policy"].id)

    assert len(entries) == 1
    assert entries[0].article.id == scenario["article"].id
    assert entries[0].framework.code == "PDPL_VN"


async def test_traceability_for_policy_without_mappings_is_empty(scenario):
    await scenario["policies"].add(scenario["policy"])

    entries = await scenario["service"].get_policy_traceability(WORKSPACE_ID, scenario["policy"].id)

    assert entries == []


async def test_traceability_for_unknown_policy_raises(scenario):
    with pytest.raises(EntityNotFoundError):
        await scenario["service"].get_policy_traceability(WORKSPACE_ID, uuid.uuid4())
