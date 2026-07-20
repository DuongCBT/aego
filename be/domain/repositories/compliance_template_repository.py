import uuid
from abc import ABC, abstractmethod

from domain.entities.compliance import ComplianceTemplate, TemplateRule


class ComplianceTemplateRepository(ABC):
    @abstractmethod
    async def get_by_id(self, template_id: uuid.UUID) -> ComplianceTemplate | None: ...

    @abstractmethod
    async def list_all(
        self, *, industry: str | None = None, status: str | None = None,
        keyword: str | None = None, page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceTemplate], int]: ...

    @abstractmethod
    async def add(self, template: ComplianceTemplate) -> None: ...

    @abstractmethod
    async def update(self, template: ComplianceTemplate) -> None: ...

    @abstractmethod
    async def list_rules(self, template_id: uuid.UUID) -> list[TemplateRule]: ...

    @abstractmethod
    async def add_rule(self, rule: TemplateRule) -> None: ...

    @abstractmethod
    async def list_covered_article_ids(self, template_id: uuid.UUID) -> list[uuid.UUID]: ...

    @abstractmethod
    async def link_article(self, template_id: uuid.UUID, article_id: uuid.UUID) -> None: ...
