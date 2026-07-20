import uuid
from datetime import datetime, timezone

import pytest

from application.services.compliance_assessment_service import ComplianceAssessmentService
from domain.entities.compliance import (
    ComplianceArticle,
    ComplianceControl,
    ComplianceFramework,
    PolicyComplianceMapping,
)
from domain.entities.policy import Policy
from domain.entities.policy_version import PolicyVersion
from domain.exceptions.errors import EntityNotFoundError, InvalidStateTransitionError
from domain.value_objects.compliance import ComplianceStatus, ControlCategory, GapStatus
from domain.value_objects.enums import PolicyStatus, Severity
from tests.fakes import (
    FakeAuditLogRepository,
    FakeComplianceArticleRepository,
    FakeComplianceAssessmentRepository,
    FakeComplianceControlRepository,
    FakeComplianceFrameworkRepository,
    FakeComplianceGapRepository,
    FakePolicyComplianceRepository,
    FakePolicyRepository,
    FakePolicyVersionRepository,
)

WORKSPACE_ID = uuid.uuid4()
ACTOR_ID = uuid.uuid4()
_NOW = datetime.now(timezone.utc)


def _framework() -> ComplianceFramework:
    return ComplianceFramework(
        id=uuid.uuid4(), code="PDPL_VN", name="Vietnam PDPL", country="VN", version="2023",
        effective_date=None, description=None, source_url=None, created_at=_NOW, updated_at=_NOW,
    )


def _article(framework_id, number="Art. 18") -> ComplianceArticle:
    return ComplianceArticle(
        id=uuid.uuid4(), framework_id=framework_id, article_number=number,
        title="Personal Data Classification", description=None, priority=Severity.HIGH,
        category=None, keywords=[], created_at=_NOW, updated_at=_NOW,
    )


def _control(article_id) -> ComplianceControl:
    return ComplianceControl(
        id=uuid.uuid4(), article_id=article_id, name="Detect Sensitive Data",
        category=ControlCategory.DETECTIVE, severity=Severity.HIGH, implementation_type=None,
        description=None, created_at=_NOW, updated_at=_NOW,
    )


def _build_service(framework, articles, controls, mapping_repo):
    gap_repo = FakeComplianceGapRepository()
    service = ComplianceAssessmentService(
        assessment_repository=FakeComplianceAssessmentRepository(),
        gap_repository=gap_repo,
        mapping_repository=mapping_repo,
        framework_repository=FakeComplianceFrameworkRepository([framework]),
        article_repository=FakeComplianceArticleRepository(articles),
        control_repository=FakeComplianceControlRepository(controls),
        audit_log_repository=FakeAuditLogRepository(),
    )
    return service, gap_repo


@pytest.fixture
def scenario():
    framework = _framework()
    article = _article(framework.id)
    control = _control(article.id)

    policies = FakePolicyRepository()
    versions = FakePolicyVersionRepository()
    mapping_repo = FakePolicyComplianceRepository(policies, versions)

    policy = Policy.create(WORKSPACE_ID, "DLP Policy", None, Severity.MEDIUM, ACTOR_ID)
    policy.status = PolicyStatus.ACTIVE
    version = PolicyVersion.create_draft(policy.id, 1, ACTOR_ID)

    return {
        "framework": framework, "article": article, "control": control,
        "policies": policies, "versions": versions, "mapping_repo": mapping_repo,
        "policy": policy, "version": version,
    }


async def test_perform_assessment_with_no_coverage_creates_a_gap_and_zero_score(scenario):
    service, gap_repo = _build_service(
        scenario["framework"], [scenario["article"]], [scenario["control"]], scenario["mapping_repo"]
    )

    assessment, score, gaps = await service.perform_assessment(
        WORKSPACE_ID, scenario["framework"].id, ACTOR_ID
    )

    assert score.overall == 0.0
    assert len(gaps) == 1
    assert gaps[0].article_id == scenario["article"].id
    assert assessment.status.value == "COMPLETED"
    assert float(assessment.score) == 0.0


async def test_perform_assessment_with_full_coverage_has_no_gaps(scenario):
    await scenario["policies"].add(scenario["policy"])
    await scenario["versions"].add(scenario["version"])
    mapping = PolicyComplianceMapping.create(
        policy_version_id=scenario["version"].id, compliance_article_id=scenario["article"].id,
        status=ComplianceStatus.COMPLIANT,
    )
    await scenario["mapping_repo"].add(mapping)

    service, gap_repo = _build_service(
        scenario["framework"], [scenario["article"]], [scenario["control"]], scenario["mapping_repo"]
    )
    assessment, score, gaps = await service.perform_assessment(
        WORKSPACE_ID, scenario["framework"].id, ACTOR_ID
    )

    assert score.overall == 100.0
    assert gaps == []


async def test_get_assessment_returns_persisted_gaps(scenario):
    service, _ = _build_service(
        scenario["framework"], [scenario["article"]], [scenario["control"]], scenario["mapping_repo"]
    )
    created, _score, _gaps = await service.perform_assessment(
        WORKSPACE_ID, scenario["framework"].id, ACTOR_ID
    )

    assessment, gaps = await service.get_assessment(WORKSPACE_ID, created.id)

    assert assessment.id == created.id
    assert len(gaps) == 1


async def test_get_assessment_from_another_workspace_raises(scenario):
    service, _ = _build_service(
        scenario["framework"], [scenario["article"]], [scenario["control"]], scenario["mapping_repo"]
    )
    created, _score, _gaps = await service.perform_assessment(
        WORKSPACE_ID, scenario["framework"].id, ACTOR_ID
    )

    with pytest.raises(EntityNotFoundError):
        await service.get_assessment(uuid.uuid4(), created.id)


async def test_analyze_gaps_returns_rich_entries_with_recommendation(scenario):
    service, _ = _build_service(
        scenario["framework"], [scenario["article"]], [scenario["control"]], scenario["mapping_repo"]
    )

    assessment, entries = await service.analyze_gaps_for_workspace(
        WORKSPACE_ID, scenario["framework"].id, ACTOR_ID
    )

    assert len(entries) == 1
    assert "Detect Sensitive Data" in entries[0].recommendation
    assert assessment.status.value == "COMPLETED"


async def test_update_gap_status_transitions_open_to_resolved(scenario):
    service, _ = _build_service(
        scenario["framework"], [scenario["article"]], [scenario["control"]], scenario["mapping_repo"]
    )
    _assessment, _score, gaps = await service.perform_assessment(
        WORKSPACE_ID, scenario["framework"].id, ACTOR_ID
    )

    updated = await service.update_gap_status(WORKSPACE_ID, gaps[0].id, GapStatus.RESOLVED, ACTOR_ID)

    assert updated.status == GapStatus.RESOLVED


async def test_update_gap_status_rejects_illegal_transition(scenario):
    service, _ = _build_service(
        scenario["framework"], [scenario["article"]], [scenario["control"]], scenario["mapping_repo"]
    )
    _assessment, _score, gaps = await service.perform_assessment(
        WORKSPACE_ID, scenario["framework"].id, ACTOR_ID
    )
    await service.update_gap_status(WORKSPACE_ID, gaps[0].id, GapStatus.RESOLVED, ACTOR_ID)

    with pytest.raises(InvalidStateTransitionError):
        await service.update_gap_status(WORKSPACE_ID, gaps[0].id, GapStatus.ACCEPTED, ACTOR_ID)


async def test_compliance_score_aggregates_across_all_frameworks(scenario):
    other_framework = _framework()
    other_article = _article(other_framework.id, "Art. 5")
    other_control = _control(other_article.id)

    service = ComplianceAssessmentService(
        assessment_repository=FakeComplianceAssessmentRepository(),
        gap_repository=FakeComplianceGapRepository(),
        mapping_repository=scenario["mapping_repo"],
        framework_repository=FakeComplianceFrameworkRepository(
            [scenario["framework"], other_framework]
        ),
        article_repository=FakeComplianceArticleRepository([scenario["article"], other_article]),
        control_repository=FakeComplianceControlRepository([scenario["control"], other_control]),
        audit_log_repository=FakeAuditLogRepository(),
    )

    result = await service.compliance_score(WORKSPACE_ID, framework_id=None)

    assert result.total_requirements == 2
    assert result.overall == 0.0


async def test_policy_coverage_lists_one_entry_per_article(scenario):
    service, _ = _build_service(
        scenario["framework"], [scenario["article"]], [scenario["control"]], scenario["mapping_repo"]
    )

    entries = await service.policy_coverage(WORKSPACE_ID, scenario["framework"].id)

    assert len(entries) == 1
    assert entries[0].status == ComplianceStatus.NON_COMPLIANT
    assert entries[0].controls[0].name == "Detect Sensitive Data"
