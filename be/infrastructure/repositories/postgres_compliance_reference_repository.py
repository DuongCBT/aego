import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.compliance import ComplianceArticle, ComplianceControl, ComplianceFramework
from domain.repositories.compliance_reference_repository import (
    ComplianceArticleRepository,
    ComplianceControlRepository,
    ComplianceFrameworkRepository,
)
from domain.value_objects.compliance import ControlCategory
from domain.value_objects.enums import Severity
from infrastructure.database.postgres.models.compliance import (
    ComplianceArticleModel,
    ComplianceControlModel,
    ComplianceFrameworkModel,
)


class PostgresComplianceFrameworkRepository(ComplianceFrameworkRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, framework_id: uuid.UUID) -> ComplianceFramework | None:
        model = await self._session.get(ComplianceFrameworkModel, framework_id)
        return _framework_to_entity(model) if model else None

    async def get_by_code(self, code: str) -> ComplianceFramework | None:
        stmt = select(ComplianceFrameworkModel).where(ComplianceFrameworkModel.code == code)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return _framework_to_entity(model) if model else None

    async def list_all(
        self, *, country: str | None = None, keyword: str | None = None,
        page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceFramework], int]:
        conditions = []
        if country:
            conditions.append(ComplianceFrameworkModel.country == country)
        if keyword:
            like = f"%{keyword}%"
            conditions.append(
                or_(ComplianceFrameworkModel.name.ilike(like), ComplianceFrameworkModel.code.ilike(like))
            )

        count_stmt = select(func.count()).select_from(ComplianceFrameworkModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(ComplianceFrameworkModel)
            .where(*conditions)
            .order_by(ComplianceFrameworkModel.name)
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_framework_to_entity(model) for model in result.scalars().all()]
        return items, total


class PostgresComplianceArticleRepository(ComplianceArticleRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, article_id: uuid.UUID) -> ComplianceArticle | None:
        model = await self._session.get(ComplianceArticleModel, article_id)
        return _article_to_entity(model) if model else None

    async def list_by_framework(self, framework_id: uuid.UUID) -> list[ComplianceArticle]:
        stmt = (
            select(ComplianceArticleModel)
            .where(ComplianceArticleModel.framework_id == framework_id)
            .order_by(ComplianceArticleModel.article_number)
        )
        result = await self._session.execute(stmt)
        return [_article_to_entity(model) for model in result.scalars().all()]

    async def list_by_ids(self, article_ids: list[uuid.UUID]) -> list[ComplianceArticle]:
        if not article_ids:
            return []
        stmt = select(ComplianceArticleModel).where(ComplianceArticleModel.id.in_(article_ids))
        result = await self._session.execute(stmt)
        return [_article_to_entity(model) for model in result.scalars().all()]


class PostgresComplianceControlRepository(ComplianceControlRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, control_id: uuid.UUID) -> ComplianceControl | None:
        model = await self._session.get(ComplianceControlModel, control_id)
        return _control_to_entity(model) if model else None

    async def list_by_article(self, article_id: uuid.UUID) -> list[ComplianceControl]:
        stmt = select(ComplianceControlModel).where(ComplianceControlModel.article_id == article_id)
        result = await self._session.execute(stmt)
        return [_control_to_entity(model) for model in result.scalars().all()]

    async def list_by_articles(self, article_ids: list[uuid.UUID]) -> list[ComplianceControl]:
        if not article_ids:
            return []
        stmt = select(ComplianceControlModel).where(ComplianceControlModel.article_id.in_(article_ids))
        result = await self._session.execute(stmt)
        return [_control_to_entity(model) for model in result.scalars().all()]

    async def list_all(
        self, *, category: str | None = None, severity: str | None = None,
        keyword: str | None = None, page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceControl], int]:
        conditions = []
        if category:
            conditions.append(ComplianceControlModel.category == category)
        if severity:
            conditions.append(ComplianceControlModel.severity == severity)
        if keyword:
            conditions.append(ComplianceControlModel.name.ilike(f"%{keyword}%"))

        count_stmt = select(func.count()).select_from(ComplianceControlModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(ComplianceControlModel)
            .where(*conditions)
            .order_by(ComplianceControlModel.name)
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_control_to_entity(model) for model in result.scalars().all()]
        return items, total


def _framework_to_entity(model: ComplianceFrameworkModel) -> ComplianceFramework:
    return ComplianceFramework(
        id=model.id, code=model.code, name=model.name, country=model.country,
        version=model.version, effective_date=model.effective_date,
        description=model.description, source_url=model.source_url,
        created_at=model.created_at, updated_at=model.updated_at,
    )


def _article_to_entity(model: ComplianceArticleModel) -> ComplianceArticle:
    return ComplianceArticle(
        id=model.id, framework_id=model.framework_id, article_number=model.article_number,
        title=model.title, description=model.description,
        priority=Severity(model.priority) if model.priority else None,
        category=model.category, keywords=list(model.keywords),
        created_at=model.created_at, updated_at=model.updated_at,
    )


def _control_to_entity(model: ComplianceControlModel) -> ComplianceControl:
    return ComplianceControl(
        id=model.id, article_id=model.article_id, name=model.name,
        category=ControlCategory(model.category),
        severity=Severity(model.severity) if model.severity else None,
        implementation_type=model.implementation_type, description=model.description,
        created_at=model.created_at, updated_at=model.updated_at,
    )
