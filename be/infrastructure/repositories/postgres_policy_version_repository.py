import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.policy_version import PolicyVersion
from domain.repositories.policy_version_repository import PolicyVersionRepository
from domain.value_objects.enums import PolicyVersionStatus
from infrastructure.database.postgres.models.policy import PolicyVersionModel


class PostgresPolicyVersionRepository(PolicyVersionRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, version_id: uuid.UUID) -> PolicyVersion | None:
        model = await self._session.get(PolicyVersionModel, version_id)
        return _to_entity(model) if model else None

    async def get_by_policy_and_number(
        self, policy_id: uuid.UUID, version_number: int
    ) -> PolicyVersion | None:
        stmt = select(PolicyVersionModel).where(
            PolicyVersionModel.policy_id == policy_id,
            PolicyVersionModel.version_number == version_number,
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _to_entity(model) if model else None

    async def list_by_policy(self, policy_id: uuid.UUID) -> list[PolicyVersion]:
        stmt = (
            select(PolicyVersionModel)
            .where(PolicyVersionModel.policy_id == policy_id)
            .order_by(PolicyVersionModel.version_number.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def get_current_draft(self, policy_id: uuid.UUID) -> PolicyVersion | None:
        return await self._get_by_status(policy_id, PolicyVersionStatus.DRAFT)

    async def get_published(self, policy_id: uuid.UUID) -> PolicyVersion | None:
        return await self._get_by_status(policy_id, PolicyVersionStatus.PUBLISHED)

    async def get_pending_review(self, policy_id: uuid.UUID) -> PolicyVersion | None:
        return await self._get_by_status(policy_id, PolicyVersionStatus.REVIEW)

    async def _get_by_status(
        self, policy_id: uuid.UUID, status: PolicyVersionStatus
    ) -> PolicyVersion | None:
        stmt = (
            select(PolicyVersionModel)
            .where(
                PolicyVersionModel.policy_id == policy_id,
                PolicyVersionModel.status == status.value,
            )
            .order_by(PolicyVersionModel.version_number.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _to_entity(model) if model else None

    async def add(self, version: PolicyVersion) -> None:
        self._session.add(
            PolicyVersionModel(
                id=version.id,
                policy_id=version.policy_id,
                version_number=version.version_number,
                status=version.status.value,
                builder_document_id=version.builder_document_id,
                policy_document_id=version.policy_document_id,
                ai_document_id=version.ai_document_id,
                created_by=version.created_by,
                published_at=version.published_at,
            )
        )
        await self._session.flush()

    async def update(self, version: PolicyVersion) -> None:
        model = await self._session.get(PolicyVersionModel, version.id)
        if model is None:
            return
        model.status = version.status.value
        model.builder_document_id = version.builder_document_id
        model.policy_document_id = version.policy_document_id
        model.ai_document_id = version.ai_document_id
        model.published_at = version.published_at
        await self._session.flush()


def _to_entity(model: PolicyVersionModel) -> PolicyVersion:
    return PolicyVersion(
        id=model.id,
        policy_id=model.policy_id,
        version_number=model.version_number,
        status=PolicyVersionStatus(model.status),
        created_by=model.created_by,
        created_at=model.created_at,
        builder_document_id=model.builder_document_id,
        policy_document_id=model.policy_document_id,
        ai_document_id=model.ai_document_id,
        published_at=model.published_at,
    )
