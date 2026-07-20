import uuid
from datetime import datetime, timezone

from domain.entities.compliance import ComplianceArticle, ComplianceControl, PolicyComplianceMapping
from domain.services.compliance_score_calculator import calculate_score, classify_score
from domain.value_objects.compliance import ComplianceStatus, ControlCategory
from domain.value_objects.enums import Severity

_NOW = datetime.now(timezone.utc)


def _article(article_id=None) -> ComplianceArticle:
    return ComplianceArticle(
        id=article_id or uuid.uuid4(), framework_id=uuid.uuid4(), article_number="Art. 1",
        title="Data Classification", description=None, priority=Severity.HIGH,
        category=None, keywords=[], created_at=_NOW, updated_at=_NOW,
    )


def _control(article_id, severity=Severity.HIGH) -> ComplianceControl:
    return ComplianceControl(
        id=uuid.uuid4(), article_id=article_id, name="Detect Sensitive Data",
        category=ControlCategory.DETECTIVE, severity=severity, implementation_type=None,
        description=None, created_at=_NOW, updated_at=_NOW,
    )


def _mapping(article_id, status) -> PolicyComplianceMapping:
    return PolicyComplianceMapping.create(
        policy_version_id=uuid.uuid4(), compliance_article_id=article_id, status=status,
    )


def test_all_articles_compliant_gives_full_score():
    article = _article()
    control = _control(article.id)
    mapping = _mapping(article.id, ComplianceStatus.COMPLIANT)

    result = calculate_score([article], {article.id: [control]}, {article.id: mapping})

    assert result.overall == 100.0
    assert result.covered_requirements == 1
    assert result.missing_requirements == 0


def test_unmapped_article_counts_against_score():
    article = _article()
    control = _control(article.id)

    result = calculate_score([article], {article.id: [control]}, {})

    assert result.overall == 0.0
    assert result.missing_requirements == 1


def test_not_applicable_article_excluded_from_score():
    article = _article()
    control = _control(article.id)
    mapping = _mapping(article.id, ComplianceStatus.NOT_APPLICABLE)

    result = calculate_score([article], {article.id: [control]}, {article.id: mapping})

    assert result.total_requirements == 0
    assert result.total_controls == 0
    assert result.overall == 0.0


def test_article_without_controls_still_counts_as_one_unit():
    article = _article()
    mapping = _mapping(article.id, ComplianceStatus.COMPLIANT)

    result = calculate_score([article], {}, {article.id: mapping})

    assert result.total_controls == 1
    assert result.satisfied_controls == 1
    assert result.overall == 100.0


def test_mixed_coverage_computes_partial_score():
    covered = _article()
    uncovered = _article()
    control_a = _control(covered.id)
    control_b = _control(uncovered.id)
    mapping = _mapping(covered.id, ComplianceStatus.COMPLIANT)

    result = calculate_score(
        [covered, uncovered],
        {covered.id: [control_a], uncovered.id: [control_b]},
        {covered.id: mapping},
    )

    assert result.overall == 50.0
    assert result.covered_requirements == 1
    assert result.missing_requirements == 1


def test_classify_score_boundaries():
    assert classify_score(100.0) == ComplianceStatus.COMPLIANT
    assert classify_score(0.0) == ComplianceStatus.NON_COMPLIANT
    assert classify_score(45.5) == ComplianceStatus.PARTIALLY_COMPLIANT
