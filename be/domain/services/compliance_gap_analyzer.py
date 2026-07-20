import uuid
from dataclasses import dataclass

from domain.entities.compliance import ComplianceArticle, ComplianceControl, PolicyComplianceMapping
from domain.value_objects.compliance import ComplianceStatus
from domain.value_objects.enums import Severity

_SEVERITY_ORDER: dict[Severity, int] = {
    Severity.LOW: 0, Severity.MEDIUM: 1, Severity.HIGH: 2, Severity.CRITICAL: 3,
}
_DEFAULT_GAP_SEVERITY = Severity.MEDIUM


@dataclass(slots=True, frozen=True)
class GapAnalysisEntry:
    """One missing/unsatisfied Requirement found by comparing current
    policies against a Framework (docs/06-api/06-compliance-api.md §18)."""

    article: ComplianceArticle
    missing_controls: list[ComplianceControl]
    severity: Severity
    recommendation: str


def analyze_gaps(
    articles: list[ComplianceArticle],
    controls_by_article: dict[uuid.UUID, list[ComplianceControl]],
    latest_mapping_by_article: dict[uuid.UUID, PolicyComplianceMapping],
) -> list[GapAnalysisEntry]:
    """Pure comparison: Current Policies (expressed as the latest
    policy_compliance mapping per article) vs a Regulation's articles. An
    article is NOT a gap if its latest mapping is COMPLIANT or NOT_APPLICABLE
    (the latter meaning the requirement was explicitly assessed as
    out-of-scope, not ignored by omission)."""
    entries: list[GapAnalysisEntry] = []
    for article in articles:
        mapping = latest_mapping_by_article.get(article.id)
        if mapping is not None and mapping.status in (
            ComplianceStatus.COMPLIANT, ComplianceStatus.NOT_APPLICABLE,
        ):
            continue

        controls = controls_by_article.get(article.id, [])
        entries.append(
            GapAnalysisEntry(
                article=article,
                missing_controls=controls,
                severity=_worst_severity(controls),
                recommendation=recommend_for_article(article, controls),
            )
        )
    return entries


def _worst_severity(controls: list[ComplianceControl]) -> Severity:
    known = [c.severity for c in controls if c.severity is not None]
    if not known:
        return _DEFAULT_GAP_SEVERITY
    return max(known, key=lambda s: _SEVERITY_ORDER[s])


def recommend_for_article(article: ComplianceArticle, controls: list[ComplianceControl]) -> str:
    """Deterministic, rule-based remediation text — the Compliance module's
    own baseline "Recommendation" (docs/03-domain/03-compliance-domain.md
    §11: 'AI may recommend remediation'). This function never calls the AI
    module: ai.gap / RecommendationService (application/services/
    recommendation_service.py) can layer a richer, model-generated
    suggestion on top for a specific PolicyVersion without this module
    depending on an AI provider being configured."""
    if not controls:
        return f"Define at least one compliance control implementing {article.article_number} - {article.title}."
    names = ", ".join(control.name for control in controls)
    return f"Implement control(s) [{names}] to satisfy {article.article_number} - {article.title}."
