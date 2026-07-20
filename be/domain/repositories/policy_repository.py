import uuid
from abc import ABC, abstractmethod

from domain.entities.policy import Policy
from domain.value_objects.enums import PolicyStatus


class PolicyRepository(ABC):
    @abstractmethod
    async def get_by_id(self, workspace_id: uuid.UUID, policy_id: uuid.UUID) -> Policy | None: ...

    @abstractmethod
    async def get_by_name(self, workspace_id: uuid.UUID, name: str) -> Policy | None: ...

    @abstractmethod
    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        status: PolicyStatus | None = None,
        search: str | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[Policy], int]:
        """Returns (items, total_count)."""

    @abstractmethod
    async def add(self, policy: Policy) -> None: ...

    @abstractmethod
    async def update(self, policy: Policy) -> None: ...
