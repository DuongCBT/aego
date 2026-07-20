import uuid

from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.compliance import ComplianceGap
from domain.repositories.compliance_gap_repository import ComplianceGapRepository
from domain.value_objects.compliance import GapStatus
from domain.value_objects.enums import Severity
from infrastructure.database.postgres.models.compliance import ComplianceAssessmentModel, ComplianceGapModel

_SEVERITY_ORDER = case(
    (ComplianceGapModel.severity == "CRITICAL", 0),
    (ComplianceGapModel.severity == "HIGH", 1),
    (ComplianceGapModel.severity == "MEDIUM", 2),
    (ComplianceGapModel.severity == "LOW", 3),
    else_=4,
)


class PostgresComplianceGapRepository(ComplianceGapRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, gap_id: uuid.UUID) -> ComplianceGap | None:
        model = await self._session.get(ComplianceGapModel, gap_id)
        return _to_entity(model) if model else None

    async def list_by_assessment(self, assessment_id: uuid.UUID) -> list[ComplianceGap]:
        stmt = (
            select(ComplianceGapModel)
            .where(ComplianceGapModel.assessment_id == assessment_id)
            .order_by(ComplianceGapModel.severity.desc())
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def list_open_by_workspace(self, workspace_id: uuid.UUID, *, limit: int = 10) -> list[ComplianceGap]:
        stmt = (
            select(ComplianceGapModel)
            .join(ComplianceAssessmentModel, ComplianceGapModel.assessment_id == ComplianceAssessmentModel.id)
            .where(
                ComplianceAssessmentModel.workspace_id == workspace_id,
                ComplianceGapModel.status == GapStatus.OPEN.value,
            )
            .order_by(_SEVERITY_ORDER, ComplianceGapModel.created_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def add(self, gap: ComplianceGap) -> None:
        self._session.add(
            ComplianceGapModel(
                id=gap.id, assessment_id=gap.assessment_id, article_id=gap.article_id,
                severity=gap.severity.value, description=gap.description, status=gap.status.value,
            )
        )
        await self._session.flush()

    async def update(self, gap: ComplianceGap) -> None:
        model = await self._session.get(ComplianceGapModel, gap.id)
        if model is None:
            return
        model.status = gap.status.value
        await self._session.flush()


def _to_entity(model: ComplianceGapModel) -> ComplianceGap:
    return ComplianceGap(
        id=model.id, assessment_id=model.assessment_id, article_id=model.article_id,
        severity=Severity(model.severity), description=model.description,
        status=GapStatus(model.status), created_at=model.created_at, updated_at=model.updated_at,
    )
