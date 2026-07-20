import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.file import FilePermissionGrant
from domain.repositories.file_permission_repository import FilePermissionRepository
from domain.value_objects.file import FileAccessLevel, FilePrincipalType
from infrastructure.database.postgres.models.file import FilePermissionModel


class PostgresFilePermissionRepository(FilePermissionRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_by_file(self, file_id: uuid.UUID) -> list[FilePermissionGrant]:
        stmt = select(FilePermissionModel).where(FilePermissionModel.file_id == file_id)
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def add(self, grant: FilePermissionGrant) -> None:
        self._session.add(
            FilePermissionModel(
                id=grant.id, file_id=grant.file_id, principal_type=grant.principal_type.value,
                principal_id=grant.principal_id, access_level=grant.access_level.value,
                granted_by=grant.granted_by,
            )
        )
        await self._session.flush()

    async def revoke(self, file_id: uuid.UUID, principal_type: str, principal_id: uuid.UUID) -> None:
        await self._session.execute(
            delete(FilePermissionModel).where(
                FilePermissionModel.file_id == file_id,
                FilePermissionModel.principal_type == principal_type,
                FilePermissionModel.principal_id == principal_id,
            )
        )
        await self._session.flush()


def _to_entity(model: FilePermissionModel) -> FilePermissionGrant:
    return FilePermissionGrant(
        id=model.id, file_id=model.file_id, principal_type=FilePrincipalType(model.principal_type),
        principal_id=model.principal_id, access_level=FileAccessLevel(model.access_level),
        granted_by=model.granted_by, granted_at=model.granted_at,
    )
