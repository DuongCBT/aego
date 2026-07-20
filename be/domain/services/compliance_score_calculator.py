import uuid
from dataclasses import dataclass

from domain.entities.compliance import ComplianceArticle, ComplianceControl, PolicyComplianceMapping
from domain.value_objects.compliance import ComplianceStatus

# NOT_APPLICABLE requirements are excluded from both the numerator and the
# denominator (an inapplicable article should neither help nor hurt the
# score); everything else the article is either fully satisfied (COMPLIANT)
# or counts against the score, matching docs/03-domain/03-compliance-domain.md
# §13: "Score = Satisfied Controls / Total Required Controls".


@dataclass(slots=True, frozen=True)
class ComplianceScoreResult:
    overall: float
    covered_requirements: int
    missing_requirements: int
    total_requirements: int
    satisfied_controls: int
    total_controls: int


def calculate_score(
    articles: list[ComplianceArticle],
    controls_by_article: dict[uuid.UUID, list[ComplianceControl]],
    latest_mapping_by_article: dict[uuid.UUID, PolicyComplianceMapping],
) -> ComplianceScoreResult:
    total_controls = 0
    satisfied_controls = 0
    covered_requirements = 0
    applicable_requirements = 0

    for article in articles:
        mapping = latest_mapping_by_article.get(article.id)
        if mapping is not None and mapping.status == ComplianceStatus.NOT_APPLICABLE:
            continue

        applicable_requirements += 1
        # An article with zero defined controls still counts as one unit of
        # required coverage, so it cannot silently disappear from the score.
        control_count = len(controls_by_article.get(article.id, [])) or 1
        total_controls += control_count

        if mapping is not None and mapping.status == ComplianceStatus.COMPLIANT:
            covered_requirements += 1
            satisfied_controls += control_count

    overall = round((satisfied_controls / total_controls) * 100, 2) if total_controls else 0.0
    return ComplianceScoreResult(
        overall=overall,
        covered_requirements=covered_requirements,
        missing_requirements=applicable_requirements - covered_requirements,
        total_requirements=applicable_requirements,
        satisfied_controls=satisfied_controls,
        total_controls=total_controls,
    )


def classify_score(overall: float) -> ComplianceStatus:
    """Derived verdict label for an assessment result (docs/06-api/06-
    compliance-api.md §15 example: {"status": "PARTIALLY_COMPLIANT"}).
    Distinct from ComplianceAssessment.status, which tracks whether the run
    itself finished (RUNNING/COMPLETED/FAILED) — this is never persisted,
    only computed on read."""
    if overall >= 100:
        return ComplianceStatus.COMPLIANT
    if overall <= 0:
        return ComplianceStatus.NON_COMPLIANT
    return ComplianceStatus.PARTIALLY_COMPLIANT
