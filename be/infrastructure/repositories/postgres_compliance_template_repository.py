import uuid

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.compliance import ComplianceTemplate, TemplateRule
from domain.repositories.compliance_template_repository import ComplianceTemplateRepository
from domain.value_objects.compliance import TemplateStatus
from infrastructure.database.postgres.models.compliance import (
    ComplianceTemplateArticleModel,
    ComplianceTemplateModel,
    ComplianceTemplateRuleModel,
)


class PostgresComplianceTemplateRepository(ComplianceTemplateRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, template_id: uuid.UUID) -> ComplianceTemplate | None:
        model = await self._session.get(ComplianceTemplateModel, template_id)
        return _template_to_entity(model) if model else None

    async def list_all(
        self, *, industry: str | None = None, status: str | None = None,
        keyword: str | None = None, page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceTemplate], int]:
        conditions = []
        if industry:
            conditions.append(ComplianceTemplateModel.industry == industry)
        if status:
            conditions.append(ComplianceTemplateModel.status == status)
        if keyword:
            conditions.append(ComplianceTemplateModel.name.ilike(f"%{keyword}%"))

        count_stmt = select(func.count()).select_from(ComplianceTemplateModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(ComplianceTemplateModel)
            .where(*conditions)
            .order_by(ComplianceTemplateModel.name)
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_template_to_entity(model) for model in result.scalars().all()]
        return items, total

    async def add(self, template: ComplianceTemplate) -> None:
        self._session.add(
            ComplianceTemplateModel(
                id=template.id, name=template.name, version=template.version,
                status=template.status.value, industry=template.industry,
                description=template.description,
            )
        )
        await self._session.flush()

    async def update(self, template: ComplianceTemplate) -> None:
        model = await self._session.get(ComplianceTemplateModel, template.id)
        if model is None:
            return
        model.name = template.name
        model.status = template.status.value
        model.industry = template.industry
        model.description = template.description
        await self._session.flush()

    async def list_rules(self, template_id: uuid.UUID) -> list[TemplateRule]:
        stmt = (
            select(ComplianceTemplateRuleModel)
            .where(ComplianceTemplateRuleModel.template_id == template_id)
            .order_by(ComplianceTemplateRuleModel.display_order)
        )
        result = await self._session.execute(stmt)
        return [_rule_to_entity(model) for model in result.scalars().all()]

    async def add_rule(self, rule: TemplateRule) -> None:
        self._session.add(
            ComplianceTemplateRuleModel(
                id=rule.id, template_id=rule.template_id, name=rule.name, field=rule.field,
                operator=rule.operator, value=rule.value, data_type=rule.data_type,
                action_kind=rule.action_kind, action_config=rule.action_config,
                priority=rule.priority, display_order=rule.display_order,
            )
        )
        await self._session.flush()

    async def list_covered_article_ids(self, template_id: uuid.UUID) -> list[uuid.UUID]:
        stmt = select(ComplianceTemplateArticleModel.article_id).where(
            ComplianceTemplateArticleModel.template_id == template_id
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def link_article(self, template_id: uuid.UUID, article_id: uuid.UUID) -> None:
        stmt = (
            pg_insert(ComplianceTemplateArticleModel)
            .values(template_id=template_id, article_id=article_id)
            .on_conflict_do_nothing()
        )
        await self._session.execute(stmt)
        await self._session.flush()


def _template_to_entity(model: ComplianceTemplateModel) -> ComplianceTemplate:
    return ComplianceTemplate(
        id=model.id, name=model.name, version=model.version,
        status=TemplateStatus(model.status), industry=model.industry,
        description=model.description, created_at=model.created_at, updated_at=model.updated_at,
    )


def _rule_to_entity(model: ComplianceTemplateRuleModel) -> TemplateRule:
    return TemplateRule(
        id=model.id, template_id=model.template_id, name=model.name, field=model.field,
        operator=model.operator, value=model.value, data_type=model.data_type,
        action_kind=model.action_kind, action_config=dict(model.action_config),
        priority=model.priority, display_order=model.display_order,
    )
