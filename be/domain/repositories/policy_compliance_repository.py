import uuid
from abc import ABC, abstractmethod

from domain.entities.compliance import PolicyComplianceMapping


class PolicyComplianceRepository(ABC):
    """Port over the append-only policy_compliance table (docs §9 'Compliance
    Mapping'). No update/delete: re-analysis inserts a new row, so only the
    latest mapping per (policy_version, article) pair is authoritative —
    callers use latest_by_workspace to resolve that."""

    @abstractmethod
    async def add(self, mapping: PolicyComplianceMapping) -> None: ...

    @abstractmethod
    async def list_by_policy_version(
        self, policy_version_id: uuid.UUID
    ) -> list[PolicyComplianceMapping]: ...

    @abstractmethod
    async def latest_by_workspace(
        self, workspace_id: uuid.UUID, article_ids: list[uuid.UUID]
    ) -> list[PolicyComplianceMapping]:
        """Most recent mapping per (policy_version, article) among the
        workspace's ACTIVE policies, restricted to the given articles.
        Used by gap analysis / coverage / score to determine what is
        currently satisfied without re-deriving it from scratch each time."""
