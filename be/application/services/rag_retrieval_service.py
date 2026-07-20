import uuid
from collections.abc import Iterable

from domain.entities.audit_log import AuditLog
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.embedding_provider import EmbeddingProvider
from domain.repositories.rag_chunk_repository import RagChunkRepository, RetrievedChunk
from domain.services.rag_citation import Citation, build_citations
from domain.services.rag_reranker import rerank

_OVER_FETCH_MULTIPLIER = 2  # fetch more than top_k so reranking has room to reorder


class RagRetrievalService:
    """The Retriever + Hybrid Search + Re-ranking bullets, composed
    (docs §12, §14). embed query -> repository hybrid_search (vector +
    keyword + metadata filter, scored) -> domain rerank (framework priority
    + freshness) -> truncate to top_k -> build citations. Callers that need
    a prompt-ready context block apply
    domain/services/rag_context_builder.build_knowledge_snippets() to the
    returned chunks themselves - kept separate so this service's return
    value stays useful for the plain "search" API response too."""

    def __init__(
        self,
        chunk_repository: RagChunkRepository,
        embedding_provider: EmbeddingProvider,
        audit_log_repository: AuditLogRepository,
        *,
        default_top_k: int,
        vector_weight: float,
        keyword_weight: float,
    ) -> None:
        self._chunks = chunk_repository
        self._embedder = embedding_provider
        self._audit_logs = audit_log_repository
        self._default_top_k = default_top_k
        self._vector_weight = vector_weight
        self._keyword_weight = keyword_weight

    async def search(
        self,
        workspace_id: uuid.UUID,
        query: str,
        actor_id: uuid.UUID | None,
        *,
        framework_id: uuid.UUID | None = None,
        tags: list[str] | None = None,
        top_k: int | None = None,
        preferred_framework_ids: Iterable[uuid.UUID] = (),
    ) -> tuple[list[RetrievedChunk], list[Citation]]:
        effective_top_k = top_k or self._default_top_k
        (query_embedding,) = await self._embedder.embed([query])

        candidates = await self._chunks.hybrid_search(
            workspace_id, query, query_embedding, framework_id=framework_id, tags=tags,
            top_k=effective_top_k * _OVER_FETCH_MULTIPLIER,
            vector_weight=self._vector_weight, keyword_weight=self._keyword_weight,
        )
        ranked = rerank(candidates, preferred_framework_ids=preferred_framework_ids)[:effective_top_k]
        citations = build_citations(ranked)

        if actor_id is not None:
            await self._audit_logs.add(
                AuditLog.record(
                    actor_id, "RagQuery", None, "RAG_SEARCH_EXECUTED",
                    {"resultCount": len(ranked), "frameworkId": str(framework_id) if framework_id else None},
                )
            )
        return ranked, citations
