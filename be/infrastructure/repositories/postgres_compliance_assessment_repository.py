import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.compliance import ComplianceAssessment
from domain.repositories.compliance_assessment_repository import ComplianceAssessmentRepository
from domain.value_objects.compliance import AssessmentRunStatus, AssessmentType
from infrastructure.database.postgres.models.compliance import ComplianceAssessmentModel


class PostgresComplianceAssessmentRepository(ComplianceAssessmentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(
        self, workspace_id: uuid.UUID, assessment_id: uuid.UUID
    ) -> ComplianceAssessment | None:
        stmt = select(ComplianceAssessmentModel).where(
            ComplianceAssessmentModel.id == assessment_id,
            ComplianceAssessmentModel.workspace_id == workspace_id,
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _to_entity(model) if model else None

    async def list_by_workspace(
        self, workspace_id: uuid.UUID, *, page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceAssessment], int]:
        conditions = [ComplianceAssessmentModel.workspace_id == workspace_id]

        count_stmt = select(func.count()).select_from(ComplianceAssessmentModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(ComplianceAssessmentModel)
            .where(*conditions)
            .order_by(ComplianceAssessmentModel.assessment_date.desc())
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_to_entity(model) for model in result.scalars().all()]
        return items, total

    async def add(self, assessment: ComplianceAssessment) -> None:
        self._session.add(
            ComplianceAssessmentModel(
                id=assessment.id, workspace_id=assessment.workspace_id,
                framework_id=assessment.framework_id, assessment_date=assessment.assessment_date,
                assessment_type=assessment.assessment_type.value, score=assessment.score,
                status=assessment.status.value, created_by=assessment.created_by,
            )
        )
        await self._session.flush()

    async def update(self, assessment: ComplianceAssessment) -> None:
        model = await self._session.get(ComplianceAssessmentModel, assessment.id)
        if model is None:
            return
        model.score = assessment.score
        model.status = assessment.status.value
        await self._session.flush()


def _to_entity(model: ComplianceAssessmentModel) -> ComplianceAssessment:
    return ComplianceAssessment(
        id=model.id, workspace_id=model.workspace_id, framework_id=model.framework_id,
        assessment_date=model.assessment_date, assessment_type=AssessmentType(model.assessment_type),
        score=model.score, status=AssessmentRunStatus(model.status),
        created_at=model.created_at, updated_at=model.updated_at, created_by=model.created_by,
    )
