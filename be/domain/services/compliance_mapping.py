import uuid
from dataclasses import dataclass

from domain.entities.compliance import ComplianceArticle, ComplianceFramework, PolicyComplianceMapping


@dataclass(slots=True, frozen=True)
class MappingTraceEntry:
    """One hop of docs/06-api/06-compliance-api.md §23 'Policy Traceability':
    Policy -> Version -> Rule -> Control -> Requirement -> Regulation,
    represented here as Mapping -> Requirement -> Regulation (the Control/
    Rule level is reached separately via ComplianceArticleRepository)."""

    mapping: PolicyComplianceMapping
    article: ComplianceArticle
    framework: ComplianceFramework


def build_traceability(
    mappings: list[PolicyComplianceMapping],
    articles_by_id: dict[uuid.UUID, ComplianceArticle],
    frameworks_by_id: dict[uuid.UUID, ComplianceFramework],
) -> list[MappingTraceEntry]:
    entries: list[MappingTraceEntry] = []
    for mapping in mappings:
        article = articles_by_id.get(mapping.compliance_article_id)
        if article is None:
            continue
        framework = frameworks_by_id.get(article.framework_id)
        if framework is None:
            continue
        entries.append(MappingTraceEntry(mapping=mapping, article=article, framework=framework))
    return entries
