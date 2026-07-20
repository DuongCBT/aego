import uuid
from datetime import datetime, timedelta, timezone

from domain.repositories.rag_chunk_repository import RetrievedChunk
from domain.services.rag_reranker import rerank
from domain.value_objects.rag import RagSourceType

_NOW = datetime.now(timezone.utc)


def _chunk(*, hybrid_score, framework_id=None, updated_at=_NOW, title="Doc") -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), document_title=title,
        source_type=RagSourceType.REGULATION, framework_id=framework_id, chunk_index=0,
        content="content", vector_score=hybrid_score, keyword_score=0.0,
        hybrid_score=hybrid_score, document_updated_at=updated_at,
    )


def test_higher_hybrid_score_ranks_first_by_default():
    low = _chunk(hybrid_score=0.2)
    high = _chunk(hybrid_score=0.8)

    result = rerank([low, high], now=_NOW)

    assert result == [high, low]


def test_preferred_framework_gets_a_boost_that_can_flip_close_scores():
    pdpl_id = uuid.uuid4()
    other_id = uuid.uuid4()
    pdpl_chunk = _chunk(hybrid_score=0.50, framework_id=pdpl_id)
    other_chunk = _chunk(hybrid_score=0.52, framework_id=other_id)

    result = rerank([other_chunk, pdpl_chunk], preferred_framework_ids={pdpl_id}, now=_NOW)

    assert result[0] is pdpl_chunk


def test_preferred_framework_bonus_does_not_override_a_large_score_gap():
    pdpl_id = uuid.uuid4()
    other_id = uuid.uuid4()
    pdpl_chunk = _chunk(hybrid_score=0.10, framework_id=pdpl_id)
    much_better_chunk = _chunk(hybrid_score=0.90, framework_id=other_id)

    result = rerank([pdpl_chunk, much_better_chunk], preferred_framework_ids={pdpl_id}, now=_NOW)

    assert result[0] is much_better_chunk


def test_fresher_document_ranks_slightly_higher_when_scores_are_tied():
    old = _chunk(hybrid_score=0.5, updated_at=_NOW - timedelta(days=730))
    fresh = _chunk(hybrid_score=0.5, updated_at=_NOW)

    result = rerank([old, fresh], now=_NOW)

    assert result[0] is fresh


def test_no_preferred_frameworks_is_a_noop_beyond_freshness():
    chunk = _chunk(hybrid_score=0.5)
    result = rerank([chunk], now=_NOW)
    assert result == [chunk]
