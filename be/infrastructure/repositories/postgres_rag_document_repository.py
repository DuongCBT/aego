import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.rag import RagDocument
from domain.repositories.rag_document_repository import RagDocumentRepository
from domain.value_objects.rag import RagDocumentStatus, RagIndexingStatus, RagSourceType
from infrastructure.database.postgres.models.rag import RagDocumentModel


class PostgresRagDocumentRepository(RagDocumentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, document_id: uuid.UUID) -> RagDocument | None:
        model = await self._session.get(RagDocumentModel, document_id)
        return _to_entity(model) if model else None

    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        source_type: RagSourceType | None = None,
        framework_id: uuid.UUID | None = None,
        status: RagDocumentStatus | None = None,
        keyword: str | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[RagDocument], int]:
        conditions = [
            or_(RagDocumentModel.workspace_id == workspace_id, RagDocumentModel.workspace_id.is_(None))
        ]
        if source_type is not None:
            conditions.append(RagDocumentModel.source_type == source_type.value)
        if framework_id is not None:
            conditions.append(RagDocumentModel.framework_id == framework_id)
        if status is not None:
            conditions.append(RagDocumentModel.status == status.value)
        if keyword:
            conditions.append(RagDocumentModel.title.ilike(f"%{keyword}%"))

        count_stmt = select(func.count()).select_from(RagDocumentModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(RagDocumentModel)
            .where(*conditions)
            .order_by(RagDocumentModel.updated_at.desc())
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_to_entity(model) for model in result.scalars().all()]
        return items, total

    async def add(self, document: RagDocument) -> None:
        self._session.add(
            RagDocumentModel(
                id=document.id, workspace_id=document.workspace_id, title=document.title,
                source_type=document.source_type.value, framework_id=document.framework_id,
                language=document.language, document_version=document.document_version,
                status=document.status.value, tags=document.tags, metadata_=document.metadata,
                created_by=document.created_by, supersedes_document_id=document.supersedes_document_id,
                indexing_status=document.indexing_status.value, indexing_error=document.indexing_error,
                original_file_name=document.original_file_name,
                original_content_type=document.original_content_type,
                original_storage_path=document.original_storage_path,
            )
        )
        await self._session.flush()

    async def update(self, document: RagDocument) -> None:
        model = await self._session.get(RagDocumentModel, document.id)
        if model is None:
            return
        model.title = document.title
        model.status = document.status.value
        model.tags = document.tags
        model.metadata_ = document.metadata
        model.indexing_status = document.indexing_status.value
        model.indexing_error = document.indexing_error
        await self._session.flush()


def _to_entity(model: RagDocumentModel) -> RagDocument:
    return RagDocument(
        id=model.id, workspace_id=model.workspace_id, title=model.title,
        source_type=RagSourceType(model.source_type), framework_id=model.framework_id,
        language=model.language, document_version=model.document_version,
        status=RagDocumentStatus(model.status), tags=list(model.tags), metadata=dict(model.metadata_),
        created_at=model.created_at, updated_at=model.updated_at, created_by=model.created_by,
        supersedes_document_id=model.supersedes_document_id,
        indexing_status=RagIndexingStatus(model.indexing_status), indexing_error=model.indexing_error,
        original_file_name=model.original_file_name, original_content_type=model.original_content_type,
        original_storage_path=model.original_storage_path,
    )
