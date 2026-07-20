import uuid
from abc import ABC, abstractmethod

from domain.entities.compliance import ComplianceArticle, ComplianceControl, ComplianceFramework


class ComplianceFrameworkRepository(ABC):
    """Read-only: frameworks are seeded/admin-maintained, never written
    through this module's API (docs §5: 'Regulations are read-only')."""

    @abstractmethod
    async def get_by_id(self, framework_id: uuid.UUID) -> ComplianceFramework | None: ...

    @abstractmethod
    async def get_by_code(self, code: str) -> ComplianceFramework | None: ...

    @abstractmethod
    async def list_all(
        self, *, country: str | None = None, keyword: str | None = None,
        page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceFramework], int]: ...


class ComplianceArticleRepository(ABC):
    @abstractmethod
    async def get_by_id(self, article_id: uuid.UUID) -> ComplianceArticle | None: ...

    @abstractmethod
    async def list_by_framework(self, framework_id: uuid.UUID) -> list[ComplianceArticle]: ...

    @abstractmethod
    async def list_by_ids(self, article_ids: list[uuid.UUID]) -> list[ComplianceArticle]: ...


class ComplianceControlRepository(ABC):
    @abstractmethod
    async def get_by_id(self, control_id: uuid.UUID) -> ComplianceControl | None: ...

    @abstractmethod
    async def list_by_article(self, article_id: uuid.UUID) -> list[ComplianceControl]: ...

    @abstractmethod
    async def list_by_articles(self, article_ids: list[uuid.UUID]) -> list[ComplianceControl]: ...

    @abstractmethod
    async def list_all(
        self, *, category: str | None = None, severity: str | None = None,
        keyword: str | None = None, page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceControl], int]: ...
