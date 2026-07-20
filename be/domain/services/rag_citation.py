"""Citation Strategy (docs/08-ai/04-rag-design.md §18): whenever an AI
response draws on retrieved knowledge, it should reference the regulation,
policy section, or internal document it came from so users can verify it."""

from dataclasses import dataclass
from typing import Any

from domain.repositories.rag_chunk_repository import RetrievedChunk
from domain.value_objects.rag import RagSourceType

_EXCERPT_LENGTH = 240


@dataclass(slots=True, frozen=True)
class Citation:
    document_id: str
    title: str
    source_type: RagSourceType
    chunk_index: int
    excerpt: str


def build_citations(chunks: list[RetrievedChunk]) -> list[Citation]:
    return [
        Citation(
            document_id=str(chunk.document_id),
            title=chunk.document_title,
            source_type=chunk.source_type,
            chunk_index=chunk.chunk_index,
            excerpt=_excerpt(chunk.content),
        )
        for chunk in chunks
    ]


def citations_to_references(citations: list[Citation]) -> list[dict[str, Any]]:
    """Matches the shape AISuggestion.references / AIMessage.citations
    already store (list[dict[str, Any]]) - see domain/entities/ai.py."""
    return [
        {
            "documentId": citation.document_id,
            "title": citation.title,
            "sourceType": citation.source_type.value,
            "chunkIndex": citation.chunk_index,
            "excerpt": citation.excerpt,
        }
        for citation in citations
    ]


def _excerpt(content: str) -> str:
    stripped = " ".join(content.split())
    if len(stripped) <= _EXCERPT_LENGTH:
        return stripped
    truncated = stripped[:_EXCERPT_LENGTH].rsplit(" ", 1)[0]
    return f"{truncated}…"
