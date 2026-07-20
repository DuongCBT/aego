import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.masking_rule import MaskingRule
from domain.repositories.masking_rule_repository import MaskingRuleRepository
from infrastructure.database.postgres.models.masking_rule import MaskingRuleModel


class PostgresMaskingRuleRepository(MaskingRuleRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, rule_id: uuid.UUID) -> MaskingRule | None:
        model = await self._session.get(MaskingRuleModel, rule_id)
        return _to_entity(model) if model else None

    async def list_by_workspace(self, workspace_id: uuid.UUID) -> list[MaskingRule]:
        stmt = (
            select(MaskingRuleModel)
            .where(MaskingRuleModel.workspace_id == workspace_id)
            .order_by(MaskingRuleModel.created_at.asc())
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def add(self, rule: MaskingRule) -> None:
        self._session.add(
            MaskingRuleModel(
                id=rule.id,
                workspace_id=rule.workspace_id,
                name=rule.name,
                sensitive_type=rule.sensitive_type,
                pattern=rule.pattern,
                replacement=rule.replacement,
                is_enabled=rule.is_enabled,
                use_token_vault=rule.use_token_vault,
                created_by=rule.created_by,
                updated_by=rule.updated_by,
            )
        )
        await self._session.flush()

    async def update(self, rule: MaskingRule) -> None:
        model = await self._session.get(MaskingRuleModel, rule.id)
        if model is None:
            return
        model.name = rule.name
        model.sensitive_type = rule.sensitive_type
        model.pattern = rule.pattern
        model.replacement = rule.replacement
        model.is_enabled = rule.is_enabled
        model.use_token_vault = rule.use_token_vault
        model.updated_by = rule.updated_by
        await self._session.flush()

    async def delete(self, rule_id: uuid.UUID) -> None:
        await self._session.execute(delete(MaskingRuleModel).where(MaskingRuleModel.id == rule_id))
        await self._session.flush()


def _to_entity(model: MaskingRuleModel) -> MaskingRule:
    return MaskingRule(
        id=model.id,
        workspace_id=model.workspace_id,
        name=model.name,
        sensitive_type=model.sensitive_type,
        pattern=model.pattern,
        replacement=model.replacement,
        is_enabled=model.is_enabled,
        use_token_vault=model.use_token_vault,
        created_at=model.created_at,
        updated_at=model.updated_at,
        created_by=model.created_by,
        updated_by=model.updated_by,
    )
