import uuid
from abc import ABC, abstractmethod

from domain.entities.compliance import ComplianceAssessment


class ComplianceAssessmentRepository(ABC):
    @abstractmethod
    async def get_by_id(
        self, workspace_id: uuid.UUID, assessment_id: uuid.UUID
    ) -> ComplianceAssessment | None: ...

    @abstractmethod
    async def list_by_workspace(
        self, workspace_id: uuid.UUID, *, page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceAssessment], int]: ...

    @abstractmethod
    async def add(self, assessment: ComplianceAssessment) -> None: ...

    @abstractmethod
    async def update(self, assessment: ComplianceAssessment) -> None: ...
