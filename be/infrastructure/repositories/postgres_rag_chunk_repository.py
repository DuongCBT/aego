import uuid

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.rag import RagChunk
from domain.repositories.rag_chunk_repository import RagChunkRepository, RetrievedChunk
from domain.value_objects.rag import RagDocumentStatus, RagSourceType
from infrastructure.database.postgres.models.rag import RagDocumentChunkModel, RagDocumentModel


class PostgresRagChunkRepository(RagChunkRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_batch(self, chunks: list[RagChunk]) -> None:
        for chunk in chunks:
            self._session.add(
                RagDocumentChunkModel(
                    id=chunk.id, document_id=chunk.document_id, workspace_id=chunk.workspace_id,
                    chunk_index=chunk.chunk_index, content=chunk.content, token_count=chunk.token_count,
                    embedding=chunk.embedding, embedding_model=chunk.embedding_model,
                    embedding_version=chunk.embedding_version,
                )
            )
        await self._session.flush()

    async def list_by_document(self, document_id: uuid.UUID) -> list[RagChunk]:
        stmt = (
            select(RagDocumentChunkModel)
            .where(RagDocumentChunkModel.document_id == document_id)
            .order_by(RagDocumentChunkModel.chunk_index)
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def delete_by_document(self, document_id: uuid.UUID) -> None:
        await self._session.execute(
            delete(RagDocumentChunkModel).where(RagDocumentChunkModel.document_id == document_id)
        )
        await self._session.flush()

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
        # docs/05-database/09-vector-database-design.md §5 query shape:
        # filter (workspace + status + metadata) BEFORE ranking, then combine
        # cosine similarity and ts_rank with the configured weights.
        vector_score = (1 - RagDocumentChunkModel.embedding.cosine_distance(query_embedding)).label(
            "vector_score"
        )
        tsquery = func.plainto_tsquery("simple", query_text)
        keyword_score = func.ts_rank(RagDocumentChunkModel.keywords, tsquery).label("keyword_score")
        hybrid_score = (vector_score * vector_weight + keyword_score * keyword_weight).label(
            "hybrid_score"
        )

        conditions = [
            or_(
                RagDocumentChunkModel.workspace_id == workspace_id,
                RagDocumentChunkModel.workspace_id.is_(None),
            ),
            RagDocumentModel.status == RagDocumentStatus.ACTIVE.value,
            RagDocumentChunkModel.embedding.is_not(None),
        ]
        if framework_id is not None:
            conditions.append(RagDocumentModel.framework_id == framework_id)
        if tags:
            conditions.append(RagDocumentModel.tags.overlap(tags))

        stmt = (
            select(
                RagDocumentChunkModel.id,
                RagDocumentChunkModel.document_id,
                RagDocumentModel.title,
                RagDocumentModel.source_type,
                RagDocumentModel.framework_id,
                RagDocumentChunkModel.chunk_index,
                RagDocumentChunkModel.content,
                vector_score,
                keyword_score,
                hybrid_score,
                RagDocumentModel.updated_at,
            )
            .join(RagDocumentModel, RagDocumentChunkModel.document_id == RagDocumentModel.id)
            .where(*conditions)
            .order_by(hybrid_score.desc())
            .limit(top_k)
        )
        result = await self._session.execute(stmt)
        return [
            RetrievedChunk(
                chunk_id=row.id, document_id=row.document_id, document_title=row.title,
                source_type=RagSourceType(row.source_type), framework_id=row.framework_id,
                chunk_index=row.chunk_index, content=row.content,
                vector_score=float(row.vector_score), keyword_score=float(row.keyword_score),
                hybrid_score=float(row.hybrid_score), document_updated_at=row.updated_at,
            )
            for row in result.all()
        ]


def _to_entity(model: RagDocumentChunkModel) -> RagChunk:
    return RagChunk(
        id=model.id, document_id=model.document_id, workspace_id=model.workspace_id,
        chunk_index=model.chunk_index, content=model.content, token_count=model.token_count or 0,
        embedding=list(model.embedding) if model.embedding is not None else None,
        embedding_model=model.embedding_model, embedding_version=model.embedding_version,
        created_at=model.created_at,
    )
