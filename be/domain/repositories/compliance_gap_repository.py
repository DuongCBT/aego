import uuid
from abc import ABC, abstractmethod

from domain.entities.compliance import ComplianceGap


class ComplianceGapRepository(ABC):
    @abstractmethod
    async def get_by_id(self, gap_id: uuid.UUID) -> ComplianceGap | None: ...

    @abstractmethod
    async def list_by_assessment(self, assessment_id: uuid.UUID) -> list[ComplianceGap]: ...

    @abstractmethod
    async def list_open_by_workspace(self, workspace_id: uuid.UUID, *, limit: int = 10) -> list[ComplianceGap]:
        """Workspace-wide (across every assessment/framework), OPEN gaps
        only, ordered by severity (CRITICAL first) then most recent —
        powers the Dashboard's Top Risk widget. ComplianceGap has no
        workspace_id of its own (only assessment_id); implementations join
        through ComplianceAssessment to scope it."""

    @abstractmethod
    async def add(self, gap: ComplianceGap) -> None: ...

    @abstractmethod
    async def update(self, gap: ComplianceGap) -> None: ...
