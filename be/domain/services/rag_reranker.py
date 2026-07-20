"""Retrieval Ranking (docs/08-ai/04-rag-design.md §14, §20): the repository's
hybrid_search already scores candidates by semantic similarity + keyword
relevance (docs §12). This layer adds the two ranking factors that require
workspace/business context the repository query doesn't have: regulatory
framework priority and document freshness."""

import uuid
from collections.abc import Iterable
from datetime import datetime, timezone

from domain.repositories.rag_chunk_repository import RetrievedChunk

# Small, deliberately conservative bonuses: hybrid_score already dominates
# ranking (docs §14 lists framework/freshness as additional factors, not
# replacements for semantic/keyword relevance).
_FRAMEWORK_PRIORITY_BONUS = 0.05
_MAX_FRESHNESS_BONUS = 0.05
_FRESHNESS_HALF_LIFE_DAYS = 365


def rerank(
    candidates: list[RetrievedChunk],
    *,
    preferred_framework_ids: Iterable[uuid.UUID] = (),
    now: datetime | None = None,
) -> list[RetrievedChunk]:
    """docs §20 'Compliance Awareness': if a workspace uses PDPL, PDPL
    documents should rank higher than unrelated frameworks. Stable sort
    (Python's sort is stable) so ties keep the repository's original
    (score-descending) order."""
    reference_time = now or datetime.now(timezone.utc)
    preferred = set(preferred_framework_ids)
    return sorted(
        candidates, key=lambda c: _adjusted_score(c, preferred, reference_time), reverse=True
    )


def _adjusted_score(chunk: RetrievedChunk, preferred_framework_ids: set, now: datetime) -> float:
    score = chunk.hybrid_score
    if chunk.framework_id is not None and chunk.framework_id in preferred_framework_ids:
        score += _FRAMEWORK_PRIORITY_BONUS

    age_days = max((now - chunk.document_updated_at).days, 0)
    score += _MAX_FRESHNESS_BONUS * (0.5 ** (age_days / _FRESHNESS_HALF_LIFE_DAYS))
    return score
