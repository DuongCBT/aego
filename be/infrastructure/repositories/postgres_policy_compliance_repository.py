import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.compliance import PolicyComplianceMapping
from domain.repositories.policy_compliance_repository import PolicyComplianceRepository
from domain.value_objects.compliance import ComplianceStatus
from infrastructure.database.postgres.models.compliance import PolicyComplianceModel
from infrastructure.database.postgres.models.policy import PolicyModel, PolicyVersionModel


class PostgresPolicyComplianceRepository(PolicyComplianceRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, mapping: PolicyComplianceMapping) -> None:
        self._session.add(
            PolicyComplianceModel(
                id=mapping.id, policy_version_id=mapping.policy_version_id,
                compliance_article_id=mapping.compliance_article_id, status=mapping.status.value,
                confidence=mapping.confidence, recommendation=mapping.recommendation,
                created_by=mapping.created_by,
            )
        )
        await self._session.flush()

    async def list_by_policy_version(
        self, policy_version_id: uuid.UUID
    ) -> list[PolicyComplianceMapping]:
        stmt = (
            select(PolicyComplianceModel)
            .where(PolicyComplianceModel.policy_version_id == policy_version_id)
            .order_by(PolicyComplianceModel.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def latest_by_workspace(
        self, workspace_id: uuid.UUID, article_ids: list[uuid.UUID]
    ) -> list[PolicyComplianceMapping]:
        if not article_ids:
            return []
        stmt = (
            select(PolicyComplianceModel)
            .join(PolicyVersionModel, PolicyComplianceModel.policy_version_id == PolicyVersionModel.id)
            .join(PolicyModel, PolicyVersionModel.policy_id == PolicyModel.id)
            .where(
                PolicyModel.workspace_id == workspace_id,
                PolicyModel.deleted_at.is_(None),
                PolicyComplianceModel.compliance_article_id.in_(article_ids),
            )
            .order_by(
                PolicyComplianceModel.compliance_article_id,
                PolicyComplianceModel.created_at.desc(),
            )
            .distinct(PolicyComplianceModel.compliance_article_id)
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]


def _to_entity(model: PolicyComplianceModel) -> PolicyComplianceMapping:
    return PolicyComplianceMapping(
        id=model.id, policy_version_id=model.policy_version_id,
        compliance_article_id=model.compliance_article_id,
        status=ComplianceStatus(model.status), confidence=model.confidence,
        recommendation=model.recommendation, created_at=model.created_at,
        created_by=model.created_by,
    )
