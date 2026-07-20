import uuid
from abc import ABC, abstractmethod

from domain.entities.masking_rule import MaskingRule


class MaskingRuleRepository(ABC):
    @abstractmethod
    async def get_by_id(self, rule_id: uuid.UUID) -> MaskingRule | None: ...

    @abstractmethod
    async def list_by_workspace(self, workspace_id: uuid.UUID) -> list[MaskingRule]:
        """Small, workspace-bounded set (user-authored settings) - no
        pagination, same precedent as roles/permissions/rule-engine
        reference lists."""

    @abstractmethod
    async def add(self, rule: MaskingRule) -> None: ...

    @abstractmethod
    async def update(self, rule: MaskingRule) -> None: ...

    @abstractmethod
    async def delete(self, rule_id: uuid.UUID) -> None: ...
