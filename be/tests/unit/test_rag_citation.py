import uuid
from datetime import datetime, timezone

from domain.repositories.rag_chunk_repository import RetrievedChunk
from domain.services.rag_citation import build_citations, citations_to_references
from domain.value_objects.rag import RagSourceType

_NOW = datetime.now(timezone.utc)


def _chunk(content: str, *, title="PDPL Article 18", chunk_index=2) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), document_title=title,
        source_type=RagSourceType.REGULATION, framework_id=None, chunk_index=chunk_index,
        content=content, vector_score=0.8, keyword_score=0.5, hybrid_score=0.7,
        document_updated_at=_NOW,
    )


def test_build_citations_one_per_chunk():
    chunks = [_chunk("Personal data must be classified."), _chunk("Consent is required.")]

    citations = build_citations(chunks)

    assert len(citations) == 2
    assert citations[0].title == "PDPL Article 18"
    assert citations[0].chunk_index == 2
    assert citations[0].document_id == str(chunks[0].document_id)


def test_short_content_is_not_truncated():
    citations = build_citations([_chunk("Short excerpt.")])
    assert citations[0].excerpt == "Short excerpt."


def test_long_content_is_truncated_with_ellipsis():
    long_content = " ".join(f"word{i}" for i in range(200))
    citations = build_citations([_chunk(long_content)])

    assert len(citations[0].excerpt) <= 241  # 240 + ellipsis char
    assert citations[0].excerpt.endswith("…")
    assert not citations[0].excerpt.endswith(" …")  # trims at a word boundary


def test_citations_to_references_matches_ai_suggestion_shape():
    citations = build_citations([_chunk("Personal data must be classified.")])

    references = citations_to_references(citations)

    assert references[0].keys() == {"documentId", "title", "sourceType", "chunkIndex", "excerpt"}
    assert references[0]["sourceType"] == "REGULATION"
