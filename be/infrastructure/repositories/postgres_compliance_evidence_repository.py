import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.compliance import ComplianceEvidence
from domain.repositories.compliance_evidence_repository import ComplianceEvidenceRepository
from domain.value_objects.compliance import EvidenceType
from infrastructure.database.postgres.models.compliance import ComplianceEvidenceModel


class PostgresComplianceEvidenceRepository(ComplianceEvidenceRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(
        self, workspace_id: uuid.UUID, evidence_id: uuid.UUID
    ) -> ComplianceEvidence | None:
        stmt = select(ComplianceEvidenceModel).where(
            ComplianceEvidenceModel.id == evidence_id,
            ComplianceEvidenceModel.workspace_id == workspace_id,
        )
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _to_entity(model) if model else None

    async def list_by_workspace(
        self, workspace_id: uuid.UUID, *, assessment_id: uuid.UUID | None = None,
        page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceEvidence], int]:
        conditions = [
            ComplianceEvidenceModel.workspace_id == workspace_id,
            ComplianceEvidenceModel.deleted_at.is_(None),
        ]
        if assessment_id is not None:
            conditions.append(ComplianceEvidenceModel.assessment_id == assessment_id)

        count_stmt = select(func.count()).select_from(ComplianceEvidenceModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(ComplianceEvidenceModel)
            .where(*conditions)
            .order_by(ComplianceEvidenceModel.created_at.desc())
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_to_entity(model) for model in result.scalars().all()]
        return items, total

    async def add(self, evidence: ComplianceEvidence) -> None:
        self._session.add(
            ComplianceEvidenceModel(
                id=evidence.id, workspace_id=evidence.workspace_id,
                assessment_id=evidence.assessment_id, evidence_type=evidence.evidence_type.value,
                title=evidence.title, description=evidence.description,
                file_name=evidence.file_name, content_type=evidence.content_type,
                size_bytes=evidence.size_bytes, storage_path=evidence.storage_path,
                created_by=evidence.created_by, deleted_at=evidence.deleted_at,
                deleted_by=evidence.deleted_by,
            )
        )
        await self._session.flush()

    async def update(self, evidence: ComplianceEvidence) -> None:
        model = await self._session.get(ComplianceEvidenceModel, evidence.id)
        if model is None:
            return
        model.deleted_at = evidence.deleted_at
        model.deleted_by = evidence.deleted_by
        await self._session.flush()


def _to_entity(model: ComplianceEvidenceModel) -> ComplianceEvidence:
    return ComplianceEvidence(
        id=model.id, workspace_id=model.workspace_id, assessment_id=model.assessment_id,
        evidence_type=EvidenceType(model.evidence_type), title=model.title,
        description=model.description, file_name=model.file_name,
        content_type=model.content_type, size_bytes=model.size_bytes,
        storage_path=model.storage_path, created_at=model.created_at,
        created_by=model.created_by, deleted_at=model.deleted_at, deleted_by=model.deleted_by,
    )
