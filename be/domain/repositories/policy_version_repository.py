import uuid
from abc import ABC, abstractmethod

from domain.entities.policy_version import PolicyVersion


class PolicyVersionRepository(ABC):
    @abstractmethod
    async def get_by_id(self, version_id: uuid.UUID) -> PolicyVersion | None: ...

    @abstractmethod
    async def get_by_policy_and_number(
        self, policy_id: uuid.UUID, version_number: int
    ) -> PolicyVersion | None: ...

    @abstractmethod
    async def list_by_policy(self, policy_id: uuid.UUID) -> list[PolicyVersion]: ...

    @abstractmethod
    async def get_current_draft(self, policy_id: uuid.UUID) -> PolicyVersion | None: ...

    @abstractmethod
    async def get_published(self, policy_id: uuid.UUID) -> PolicyVersion | None:
        """At most one row can have this status (DB partial-unique index)."""

    @abstractmethod
    async def get_pending_review(self, policy_id: uuid.UUID) -> PolicyVersion | None:
        """Version currently In Review, if any — used to couple Policy-level
        approve/reject actions to their underlying version snapshot."""

    @abstractmethod
    async def add(self, version: PolicyVersion) -> None: ...

    @abstractmethod
    async def update(self, version: PolicyVersion) -> None: ...
