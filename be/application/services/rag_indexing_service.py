import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.rag import RagChunk, RagDocument
from domain.exceptions.errors import AIProviderError, BusinessRuleViolationError, EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.embedding_provider import EmbeddingProvider
from domain.repositories.file_storage import FileStorage
from domain.repositories.rag_chunk_repository import RagChunkRepository
from domain.repositories.rag_document_repository import RagDocumentRepository
from domain.repositories.text_extractor import TextExtractor
from domain.services.rag_chunker import chunk_text


class RagIndexingService:
    """Chunking + Embedding Generation + Vector Storage + the pipeline-state
    half of Background Indexing (docs §6, §9-11). Runs as a FastAPI
    BackgroundTask scheduled by the upload endpoint (see api/routers/
    rag.py) - this codebase has no durable task queue (Celery/RQ/Arq) yet,
    so indexing survives the current process but not a restart mid-run;
    flagged as a v1 limitation, not silently glossed over."""

    def __init__(
        self,
        document_repository: RagDocumentRepository,
        chunk_repository: RagChunkRepository,
        embedding_provider: EmbeddingProvider,
        file_storage: FileStorage,
        text_extractor: TextExtractor,
        audit_log_repository: AuditLogRepository,
        *,
        chunk_size_tokens: int,
        overlap_ratio: float,
    ) -> None:
        self._documents = document_repository
        self._chunks = chunk_repository
        self._embedder = embedding_provider
        self._storage = file_storage
        self._extractor = text_extractor
        self._audit_logs = audit_log_repository
        self._chunk_size_tokens = chunk_size_tokens
        self._overlap_ratio = overlap_ratio

    async def index_document(self, document_id: uuid.UUID, text: str, actor_id: uuid.UUID) -> None:
        document = await self._documents.get_by_id(document_id)
        if document is None:
            return  # deleted before the background task ran; nothing to index

        try:
            document.start_chunking()
            await self._documents.update(document)

            text_chunks = chunk_text(
                text, chunk_size_tokens=self._chunk_size_tokens, overlap_ratio=self._overlap_ratio
            )
            if not text_chunks:
                document.fail_indexing("No extractable text content")
                await self._documents.update(document)
                return

            document.start_embedding()
            await self._documents.update(document)

            embeddings = await self._embedder.embed([chunk.content for chunk in text_chunks])

            existing_chunks = await self._chunks.list_by_document(document_id)
            next_embedding_version = max((c.embedding_version for c in existing_chunks), default=0) + 1

            rag_chunks = [
                RagChunk.create(
                    document_id, document.workspace_id, text_chunk.index, text_chunk.content,
                    text_chunk.token_count, self._embedder.model_name,
                    embedding=embedding, embedding_version=next_embedding_version,
                )
                for text_chunk, embedding in zip(text_chunks, embeddings, strict=True)
            ]

            await self._chunks.delete_by_document(document_id)
            await self._chunks.add_batch(rag_chunks)

            document.complete_indexing()
            await self._documents.update(document)

            await self._audit_logs.add(
                AuditLog.record(
                    actor_id, "RagDocument", document.id, "RAG_DOCUMENT_INDEXED",
                    {"chunkCount": len(rag_chunks), "embeddingVersion": next_embedding_version},
                )
            )
        except AIProviderError as exc:
            document.fail_indexing(str(exc))
            await self._documents.update(document)

    async def reindex_document(
        self, workspace_id: uuid.UUID, document_id: uuid.UUID, actor_id: uuid.UUID
    ) -> RagDocument:
        """Re-extracts from the stored original file and re-runs the full
        pipeline, bumping embedding_version (docs §25 'Embedding rebuild
        capability'). Requires the original file to still be stored - a
        document ingested from raw_text with no file has nothing to
        re-extract from, so callers must re-upload a new version instead."""
        document = await self._documents.get_by_id(document_id)
        if document is None or (document.workspace_id is not None and document.workspace_id != workspace_id):
            raise EntityNotFoundError("RagDocument", str(document_id))
        if document.original_storage_path is None:
            raise BusinessRuleViolationError(
                "This document has no stored source file to re-extract from; upload a new version instead"
            )

        content = await self._storage.load(document.original_storage_path)
        text = self._extractor.extract(
            file_name=document.original_file_name or document.title, content=content
        )
        await self.index_document(document_id, text, actor_id)

        refreshed = await self._documents.get_by_id(document_id)
        assert refreshed is not None  # just fetched successfully above
        return refreshed
