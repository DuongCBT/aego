import uuid
from datetime import datetime, timezone

from domain.repositories.rag_chunk_repository import RetrievedChunk
from domain.services.rag_context_builder import build_knowledge_snippets
from domain.value_objects.rag import RagSourceType

_NOW = datetime.now(timezone.utc)


def _chunk(content: str, *, title: str, chunk_index: int) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), document_title=title,
        source_type=RagSourceType.REGULATION, framework_id=None, chunk_index=chunk_index,
        content=content, vector_score=0.8, keyword_score=0.5, hybrid_score=0.7,
        document_updated_at=_NOW,
    )


def test_empty_chunks_produce_no_snippets():
    assert build_knowledge_snippets([]) == []


def test_each_chunk_becomes_a_labeled_snippet():
    chunks = [
        _chunk("Personal data must be classified.", title="PDPL Article 18", chunk_index=2),
        _chunk("Consent is required for processing.", title="PDPL Article 20", chunk_index=0),
    ]

    snippets = build_knowledge_snippets(chunks)

    assert len(snippets) == 2
    assert snippets[0].startswith("[PDPL Article 18 - chunk 2]")
    assert "Personal data must be classified." in snippets[0]
    assert snippets[1].startswith("[PDPL Article 20 - chunk 0]")


def test_snippet_order_matches_input_order():
    chunks = [_chunk(f"content {i}", title="Doc", chunk_index=i) for i in range(3)]
    snippets = build_knowledge_snippets(chunks)
    assert [f"content {i}" in s for i, s in enumerate(snippets)] == [True, True, True]
