import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.masking_rule import MaskingRule
from domain.exceptions.errors import EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.masking_rule_repository import MaskingRuleRepository


class MaskingRuleService:
    """Workspace-scoped CRUD for Settings' masking rules (Rule Engine's
    read-only pattern/dictionary catalogs stay in
    application/services/rule_engine_service.py - this is the persisted,
    toggleable counterpart requested for the frontend Settings page)."""

    def __init__(
        self, masking_rule_repository: MaskingRuleRepository, audit_log_repository: AuditLogRepository
    ) -> None:
        self._rules = masking_rule_repository
        self._audit_logs = audit_log_repository

    async def list_rules(self, workspace_id: uuid.UUID) -> list[MaskingRule]:
        return await self._rules.list_by_workspace(workspace_id)

    async def create_rule(
        self,
        workspace_id: uuid.UUID,
        name: str,
        sensitive_type: str,
        pattern: str,
        replacement: str,
        actor_id: uuid.UUID,
        *,
        use_token_vault: bool = False,
    ) -> MaskingRule:
        rule = MaskingRule.create(
            workspace_id, name, sensitive_type, pattern, replacement, actor_id, use_token_vault=use_token_vault
        )
        await self._rules.add(rule)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "MaskingRule", rule.id, "MASKING_RULE_CREATED", {"name": name},
                workspace_id=workspace_id,
            )
        )
        return rule

    async def update_rule(
        self,
        workspace_id: uuid.UUID,
        rule_id: uuid.UUID,
        actor_id: uuid.UUID,
        *,
        name: str | None = None,
        sensitive_type: str | None = None,
        pattern: str | None = None,
        replacement: str | None = None,
        use_token_vault: bool | None = None,
        is_enabled: bool | None = None,
    ) -> MaskingRule:
        rule = await self._require_rule(workspace_id, rule_id)
        rule.update(
            actor_id, name=name, sensitive_type=sensitive_type, pattern=pattern,
            replacement=replacement, use_token_vault=use_token_vault,
        )
        if is_enabled is not None:
            rule.set_enabled(is_enabled, actor_id)
        await self._rules.update(rule)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "MaskingRule", rule.id, "MASKING_RULE_UPDATED", {}, workspace_id=workspace_id,
            )
        )
        return rule

    async def delete_rule(self, workspace_id: uuid.UUID, rule_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        rule = await self._require_rule(workspace_id, rule_id)
        await self._rules.delete(rule.id)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "MaskingRule", rule.id, "MASKING_RULE_DELETED", {"name": rule.name},
                workspace_id=workspace_id,
            )
        )

    async def _require_rule(self, workspace_id: uuid.UUID, rule_id: uuid.UUID) -> MaskingRule:
        rule = await self._rules.get_by_id(rule_id)
        if rule is None or rule.workspace_id != workspace_id:
            raise EntityNotFoundError("MaskingRule", str(rule_id))
        return rule
