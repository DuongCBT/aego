import uuid
from datetime import datetime, timezone

from domain.entities.compliance import ComplianceArticle, ComplianceControl, PolicyComplianceMapping
from domain.services.compliance_gap_analyzer import analyze_gaps, recommend_for_article
from domain.value_objects.compliance import ComplianceStatus, ControlCategory
from domain.value_objects.enums import Severity

_NOW = datetime.now(timezone.utc)


def _article(number="Art. 1") -> ComplianceArticle:
    return ComplianceArticle(
        id=uuid.uuid4(), framework_id=uuid.uuid4(), article_number=number,
        title="Cross-border Transfer", description=None, priority=Severity.HIGH,
        category=None, keywords=[], created_at=_NOW, updated_at=_NOW,
    )


def _control(article_id, name="Restrict Cloud Upload", severity=Severity.CRITICAL) -> ComplianceControl:
    return ComplianceControl(
        id=uuid.uuid4(), article_id=article_id, name=name, category=ControlCategory.PREVENTIVE,
        severity=severity, implementation_type=None, description=None, created_at=_NOW, updated_at=_NOW,
    )


def _mapping(article_id, status) -> PolicyComplianceMapping:
    return PolicyComplianceMapping.create(
        policy_version_id=uuid.uuid4(), compliance_article_id=article_id, status=status,
    )


def test_compliant_article_produces_no_gap():
    article = _article()
    mapping = _mapping(article.id, ComplianceStatus.COMPLIANT)

    gaps = analyze_gaps([article], {}, {article.id: mapping})

    assert gaps == []


def test_not_applicable_article_produces_no_gap():
    article = _article()
    mapping = _mapping(article.id, ComplianceStatus.NOT_APPLICABLE)

    gaps = analyze_gaps([article], {}, {article.id: mapping})

    assert gaps == []


def test_unmapped_article_produces_a_gap_with_worst_control_severity():
    article = _article()
    low = _control(article.id, "Log File Transfer", Severity.LOW)
    critical = _control(article.id, "Block USB Copy", Severity.CRITICAL)

    gaps = analyze_gaps([article], {article.id: [low, critical]}, {})

    assert len(gaps) == 1
    assert gaps[0].severity == Severity.CRITICAL
    assert set(c.name for c in gaps[0].missing_controls) == {"Log File Transfer", "Block USB Copy"}


def test_non_compliant_mapping_still_produces_a_gap():
    article = _article()
    mapping = _mapping(article.id, ComplianceStatus.NON_COMPLIANT)

    gaps = analyze_gaps([article], {}, {article.id: mapping})

    assert len(gaps) == 1


def test_gap_without_any_defined_controls_defaults_to_medium_severity():
    article = _article()

    gaps = analyze_gaps([article], {}, {})

    assert gaps[0].severity == Severity.MEDIUM
    assert "Define at least one compliance control" in gaps[0].recommendation


def test_recommendation_names_the_missing_controls():
    article = _article("Art. 18")
    control = _control(article.id, "Encrypt Email Attachment")

    text = recommend_for_article(article, [control])

    assert "Encrypt Email Attachment" in text
    assert "Art. 18" in text
