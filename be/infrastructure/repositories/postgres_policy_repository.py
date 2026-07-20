import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.policy import Policy
from domain.repositories.policy_repository import PolicyRepository
from domain.value_objects.enums import PolicyStatus, Severity
from infrastructure.database.postgres.models.policy import PolicyModel


class PostgresPolicyRepository(PolicyRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, workspace_id: uuid.UUID, policy_id: uuid.UUID) -> Policy | None:
        stmt = select(PolicyModel).where(
            PolicyModel.id == policy_id, PolicyModel.workspace_id == workspace_id
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _to_entity(model) if model else None

    async def get_by_name(self, workspace_id: uuid.UUID, name: str) -> Policy | None:
        stmt = select(PolicyModel).where(
            PolicyModel.workspace_id == workspace_id,
            PolicyModel.name == name,
            PolicyModel.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _to_entity(model) if model else None

    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        status: PolicyStatus | None = None,
        search: str | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[Policy], int]:
        conditions = [PolicyModel.workspace_id == workspace_id, PolicyModel.deleted_at.is_(None)]
        if status is not None:
            conditions.append(PolicyModel.status == status.value)
        if search:
            like = f"%{search}%"
            conditions.append(
                or_(PolicyModel.name.ilike(like), PolicyModel.description.ilike(like))
            )

        count_stmt = select(func.count()).select_from(PolicyModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(PolicyModel)
            .where(*conditions)
            .order_by(PolicyModel.updated_at.desc())
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_to_entity(model) for model in result.scalars().all()]
        return items, total

    async def add(self, policy: Policy) -> None:
        self._session.add(
            PolicyModel(
                id=policy.id,
                workspace_id=policy.workspace_id,
                name=policy.name,
                description=policy.description,
                severity=policy.severity.value,
                status=policy.status.value,
                current_version=policy.current_version,
                owner_id=policy.owner_id,
                deleted_at=policy.deleted_at,
            )
        )
        await self._session.flush()

    async def update(self, policy: Policy) -> None:
        model = await self._session.get(PolicyModel, policy.id)
        if model is None:
            return
        model.name = policy.name
        model.description = policy.description
        model.severity = policy.severity.value
        model.status = policy.status.value
        model.current_version = policy.current_version
        model.deleted_at = policy.deleted_at
        await self._session.flush()


def _to_entity(model: PolicyModel) -> Policy:
    return Policy(
        id=model.id,
        workspace_id=model.workspace_id,
        name=model.name,
        description=model.description,
        severity=Severity(model.severity),
        status=PolicyStatus(model.status),
        current_version=model.current_version,
        owner_id=model.owner_id,
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
    )
