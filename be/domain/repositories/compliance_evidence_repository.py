import uuid
from abc import ABC, abstractmethod

from domain.entities.compliance import ComplianceEvidence


class ComplianceEvidenceRepository(ABC):
    @abstractmethod
    async def get_by_id(
        self, workspace_id: uuid.UUID, evidence_id: uuid.UUID
    ) -> ComplianceEvidence | None: ...

    @abstractmethod
    async def list_by_workspace(
        self, workspace_id: uuid.UUID, *, assessment_id: uuid.UUID | None = None,
        page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceEvidence], int]: ...

    @abstractmethod
    async def add(self, evidence: ComplianceEvidence) -> None: ...

    @abstractmethod
    async def update(self, evidence: ComplianceEvidence) -> None: ...
