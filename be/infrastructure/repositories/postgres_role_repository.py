import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.user import Permission, Role
from domain.repositories.role_repository import PermissionRepository, RoleRepository
from infrastructure.database.postgres.models.user import PermissionModel, RoleModel


class PostgresRoleRepository(RoleRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, role_id: uuid.UUID) -> Role | None:
        model = await self._session.get(RoleModel, role_id)
        return _role_to_entity(model) if model else None

    async def get_by_name(self, name: str) -> Role | None:
        stmt = select(RoleModel).where(RoleModel.name == name)
        model = (await self._session.execute(stmt)).scalar_one_or_none()
        return _role_to_entity(model) if model else None

    async def list_all(self) -> list[Role]:
        result = await self._session.execute(select(RoleModel).order_by(RoleModel.name))
        return [_role_to_entity(model) for model in result.scalars().all()]


class PostgresPermissionRepository(PermissionRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_all(self) -> list[Permission]:
        result = await self._session.execute(
            select(PermissionModel).order_by(PermissionModel.code)
        )
        return [
            Permission(id=model.id, code=model.code, description=model.description)
            for model in result.scalars().all()
        ]


def _role_to_entity(model: RoleModel) -> Role:
    return Role(
        id=model.id,
        name=model.name,
        description=model.description,
        permissions=[
            Permission(id=p.id, code=p.code, description=p.description)
            for p in model.permissions
        ],
    )
