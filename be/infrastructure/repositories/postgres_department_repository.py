import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.department import Department
from domain.repositories.department_repository import DepartmentRepository
from infrastructure.database.postgres.models.department import DepartmentModel
from infrastructure.database.postgres.models.user import UserModel


class PostgresDepartmentRepository(DepartmentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(
        self, workspace_id: uuid.UUID, department_id: uuid.UUID
    ) -> Department | None:
        stmt = select(DepartmentModel).where(
            DepartmentModel.id == department_id,
            DepartmentModel.workspace_id == workspace_id,
            DepartmentModel.deleted_at.is_(None),
        )
        model = (await self._session.execute(stmt)).scalar_one_or_none()
        return _to_entity(model) if model else None

    async def get_by_name(self, workspace_id: uuid.UUID, name: str) -> Department | None:
        stmt = select(DepartmentModel).where(
            DepartmentModel.workspace_id == workspace_id,
            DepartmentModel.name == name,
            DepartmentModel.deleted_at.is_(None),
        )
        model = (await self._session.execute(stmt)).scalar_one_or_none()
        return _to_entity(model) if model else None

    async def list_by_workspace(self, workspace_id: uuid.UUID) -> list[Department]:
        stmt = (
            select(DepartmentModel)
            .where(
                DepartmentModel.workspace_id == workspace_id,
                DepartmentModel.deleted_at.is_(None),
            )
            .order_by(DepartmentModel.name)
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def count_users(self, department_id: uuid.UUID) -> int:
        stmt = (
            select(func.count())
            .select_from(UserModel)
            .where(UserModel.department_id == department_id, UserModel.deleted_at.is_(None))
        )
        return (await self._session.execute(stmt)).scalar_one()

    async def add(self, department: Department) -> None:
        self._session.add(
            DepartmentModel(
                id=department.id,
                workspace_id=department.workspace_id,
                name=department.name,
                description=department.description,
            )
        )
        await self._session.flush()

    async def update(self, department: Department) -> None:
        model = await self._session.get(DepartmentModel, department.id)
        if model is None:
            return
        model.name = department.name
        model.description = department.description
        model.deleted_at = department.deleted_at
        await self._session.flush()


def _to_entity(model: DepartmentModel) -> Department:
    return Department(
        id=model.id,
        workspace_id=model.workspace_id,
        name=model.name,
        description=model.description,
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
    )
