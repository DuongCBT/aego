import uuid

from domain.entities.compliance import ComplianceArticle, ComplianceControl, ComplianceFramework
from domain.exceptions.errors import EntityNotFoundError
from domain.repositories.compliance_reference_repository import (
    ComplianceArticleRepository,
    ComplianceControlRepository,
    ComplianceFrameworkRepository,
)


class ComplianceCatalogService:
    """Read-only access to the Framework -> Requirement -> Control reference
    catalog (docs/03-domain/03-compliance-domain.md §5-§7). This data is
    global (not workspace-scoped) and maintained by seed/admin tooling —
    'Regulations are read-only' (§5), so this service exposes no writes."""

    def __init__(
        self,
        framework_repository: ComplianceFrameworkRepository,
        article_repository: ComplianceArticleRepository,
        control_repository: ComplianceControlRepository,
    ) -> None:
        self._frameworks = framework_repository
        self._articles = article_repository
        self._controls = control_repository

    # -- Framework -----------------------------------------------------

    async def list_frameworks(
        self, *, country: str | None = None, keyword: str | None = None,
        page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceFramework], int]:
        return await self._frameworks.list_all(country=country, keyword=keyword, page=page, size=size)

    async def get_framework(self, framework_id: uuid.UUID) -> ComplianceFramework:
        framework = await self._frameworks.get_by_id(framework_id)
        if framework is None:
            raise EntityNotFoundError("ComplianceFramework", str(framework_id))
        return framework

    # -- Requirement (Article) ------------------------------------------

    async def list_requirements(self, framework_id: uuid.UUID) -> list[ComplianceArticle]:
        await self.get_framework(framework_id)  # existence guard
        return await self._articles.list_by_framework(framework_id)

    async def get_requirement(self, article_id: uuid.UUID) -> ComplianceArticle:
        article = await self._articles.get_by_id(article_id)
        if article is None:
            raise EntityNotFoundError("ComplianceRequirement", str(article_id))
        return article

    async def get_requirement_with_controls(
        self, article_id: uuid.UUID
    ) -> tuple[ComplianceArticle, list[ComplianceControl]]:
        article = await self.get_requirement(article_id)
        controls = await self._controls.list_by_article(article_id)
        return article, controls

    # -- Control ---------------------------------------------------------

    async def list_controls(
        self, *, category: str | None = None, severity: str | None = None,
        keyword: str | None = None, page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceControl], int]:
        return await self._controls.list_all(
            category=category, severity=severity, keyword=keyword, page=page, size=size
        )

    async def get_control(self, control_id: uuid.UUID) -> ComplianceControl:
        control = await self._controls.get_by_id(control_id)
        if control is None:
            raise EntityNotFoundError("ComplianceControl", str(control_id))
        return control
