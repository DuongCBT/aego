import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from domain.entities.rag import RagChunk
from domain.value_objects.rag import RagSourceType


@dataclass(slots=True, frozen=True)
class RetrievedChunk:
    """One hybrid-search result row (docs/05-database/09-vector-database-
    design.md §5) - carries enough joined document metadata that reranking
    and citation building never need a second query."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    document_title: str
    source_type: RagSourceType
    framework_id: uuid.UUID | None
    chunk_index: int
    content: str
    vector_score: float
    keyword_score: float
    hybrid_score: float
    document_updated_at: datetime


class RagChunkRepository(ABC):
    @abstractmethod
    async def add_batch(self, chunks: list[RagChunk]) -> None: ...

    @abstractmethod
    async def list_by_document(self, document_id: uuid.UUID) -> list[RagChunk]: ...

    @abstractmethod
    async def delete_by_document(self, document_id: uuid.UUID) -> None:
        """Used by re-indexing (docs §25 embedding rebuild): old chunks are
        replaced wholesale rather than diffed."""

    @abstractmethod
    async def hybrid_search(
        self,
        workspace_id: uuid.UUID,
        query_text: str,
        query_embedding: list[float],
        *,
        framework_id: uuid.UUID | None = None,
        tags: list[str] | None = None,
        top_k: int = 8,
        vector_weight: float = 0.7,
        keyword_weight: float = 0.3,
    ) -> list[RetrievedChunk]:
        """Keyword + Vector + Metadata filtering = Hybrid Retrieval (docs
        §12). Metadata filtering (workspace/framework/tags) happens BEFORE
        ranking (docs §13), matching the query shape in
        docs/05-database/09-vector-database-design.md §5."""
