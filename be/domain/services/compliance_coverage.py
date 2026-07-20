import uuid
from dataclasses import dataclass

from domain.entities.compliance import ComplianceArticle, ComplianceControl, PolicyComplianceMapping
from domain.value_objects.compliance import ComplianceStatus


@dataclass(slots=True, frozen=True)
class CoverageEntry:
    """One row of docs/06-api/06-compliance-api.md §17 'Compliance Coverage':
    a Requirement's current satisfaction state, by Regulation/Requirement/
    Control/Policy."""

    article: ComplianceArticle
    controls: list[ComplianceControl]
    status: ComplianceStatus
    policy_version_id: uuid.UUID | None


def build_coverage(
    articles: list[ComplianceArticle],
    controls_by_article: dict[uuid.UUID, list[ComplianceControl]],
    latest_mapping_by_article: dict[uuid.UUID, PolicyComplianceMapping],
) -> list[CoverageEntry]:
    entries: list[CoverageEntry] = []
    for article in articles:
        mapping = latest_mapping_by_article.get(article.id)
        status = mapping.status if mapping is not None else ComplianceStatus.NON_COMPLIANT
        policy_version_id = mapping.policy_version_id if mapping is not None else None
        entries.append(
            CoverageEntry(
                article=article, controls=controls_by_article.get(article.id, []),
                status=status, policy_version_id=policy_version_id,
            )
        )
    return entries
