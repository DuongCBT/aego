import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.file import FileAsset
from domain.repositories.file_repository import FileRepository
from domain.value_objects.file import FileCategory
from infrastructure.database.postgres.models.file import FileModel


class PostgresFileRepository(FileRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, file_id: uuid.UUID) -> FileAsset | None:
        model = await self._session.get(FileModel, file_id)
        return _to_entity(model) if model and model.deleted_at is None else None

    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        category: FileCategory | None = None,
        keyword: str | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[FileAsset], int]:
        conditions = [FileModel.workspace_id == workspace_id, FileModel.deleted_at.is_(None)]
        if category is not None:
            conditions.append(FileModel.category == category.value)
        if keyword:
            conditions.append(FileModel.file_name.ilike(f"%{keyword}%"))

        count_stmt = select(func.count()).select_from(FileModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(FileModel)
            .where(*conditions)
            .order_by(FileModel.updated_at.desc())
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_to_entity(model) for model in result.scalars().all()]
        return items, total

    async def add(self, file: FileAsset) -> None:
        self._session.add(
            FileModel(
                id=file.id, workspace_id=file.workspace_id, file_name=file.file_name,
                category=file.category.value, is_shared=file.is_shared,
                current_version_id=file.current_version_id, tags=file.tags, metadata_=file.metadata,
                created_by=file.created_by, updated_by=file.updated_by,
                deleted_at=file.deleted_at, deleted_by=file.deleted_by,
            )
        )
        await self._session.flush()

    async def update(self, file: FileAsset) -> None:
        model = await self._session.get(FileModel, file.id)
        if model is None:
            return
        model.file_name = file.file_name
        model.is_shared = file.is_shared
        model.current_version_id = file.current_version_id
        model.tags = file.tags
        model.metadata_ = file.metadata
        model.updated_by = file.updated_by
        model.deleted_at = file.deleted_at
        model.deleted_by = file.deleted_by
        await self._session.flush()


def _to_entity(model: FileModel) -> FileAsset:
    return FileAsset(
        id=model.id, workspace_id=model.workspace_id, file_name=model.file_name,
        category=FileCategory(model.category), is_shared=model.is_shared,
        current_version_id=model.current_version_id, tags=list(model.tags),
        metadata=dict(model.metadata_), created_at=model.created_at, updated_at=model.updated_at,
        created_by=model.created_by, updated_by=model.updated_by,
        deleted_at=model.deleted_at, deleted_by=model.deleted_by,
    )
