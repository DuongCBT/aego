import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.builder import ActionData, BuilderEdge, BuilderGraph, BuilderNode, ConditionData, Position
from domain.entities.compliance import ComplianceTemplate, TemplateRule
from domain.entities.policy import Policy
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.builder_repository import BuilderRepository
from domain.repositories.compliance_template_repository import ComplianceTemplateRepository
from domain.repositories.policy_version_repository import PolicyVersionRepository
from domain.value_objects.builder import ActionKind, ConditionDataType, ConditionOperator, NodeType
from domain.value_objects.compliance import TemplateStatus
from domain.value_objects.enums import Severity


class ComplianceTemplateService:
    """Read access to Compliance Templates plus 'Apply Template' (docs/06-api/
    06-compliance-api.md §12: 'Create a Draft Policy from a Compliance
    Template'). Template authoring itself has no documented public endpoint —
    templates are curated via admin/seed tooling, the same way
    compliance_frameworks are (docs §5: 'Regulations are read-only')."""

    def __init__(
        self,
        template_repository: ComplianceTemplateRepository,
        builder_repository: BuilderRepository,
        policy_version_repository: PolicyVersionRepository,
        audit_log_repository: AuditLogRepository,
        policy_service,
    ) -> None:
        self._templates = template_repository
        self._builders = builder_repository
        self._versions = policy_version_repository
        self._audit_logs = audit_log_repository
        self._policy_service = policy_service

    async def get_template(self, template_id: uuid.UUID) -> ComplianceTemplate:
        template = await self._templates.get_by_id(template_id)
        if template is None:
            raise EntityNotFoundError("ComplianceTemplate", str(template_id))
        return template

    async def list_templates(
        self, *, industry: str | None = None, status: str | None = None,
        keyword: str | None = None, page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceTemplate], int]:
        return await self._templates.list_all(
            industry=industry, status=status, keyword=keyword, page=page, size=size
        )

    async def get_template_detail(
        self, template_id: uuid.UUID
    ) -> tuple[ComplianceTemplate, list[TemplateRule], list[uuid.UUID]]:
        template = await self.get_template(template_id)
        rules = await self._templates.list_rules(template_id)
        covered_article_ids = await self._templates.list_covered_article_ids(template_id)
        return template, rules, covered_article_ids

    async def apply_template(
        self, workspace_id: uuid.UUID, template_id: uuid.UUID, policy_name: str, actor_id: uuid.UUID,
    ) -> tuple[Policy, BuilderGraph]:
        """Creates a new Draft Policy (docs §8: 'Applying a Template creates
        a new Policy') and compiles the template's rules straight into that
        Policy's Builder canvas, reusing the same Condition/Action node
        vocabulary the Builder module already validates and executes."""
        template = await self.get_template(template_id)
        if template.status != TemplateStatus.PUBLISHED:
            raise BusinessRuleViolationError(
                f"Template '{template.name}' is {template.status.value}; "
                "only a Published template can be applied"
            )
        rules = await self._templates.list_rules(template_id)

        policy = await self._policy_service.create_policy(
            workspace_id=workspace_id,
            name=policy_name,
            description=f"Generated from compliance template '{template.name}'",
            severity=Severity.MEDIUM,
            owner_id=actor_id,
        )
        draft_version = (await self._policy_service.list_versions(workspace_id, policy.id))[0]

        graph = _compile_rules_to_graph(str(draft_version.id), rules)
        document_id = await self._builders.save(graph)
        graph.document_id = document_id

        draft_version.builder_document_id = document_id
        await self._versions.update(draft_version)

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "Policy", policy.id, "COMPLIANCE_TEMPLATE_APPLIED",
                {"templateId": str(template_id), "templateName": template.name, "ruleCount": len(rules)},
            )
        )
        return policy, graph


def _compile_rules_to_graph(policy_version_id: str, rules: list[TemplateRule]) -> BuilderGraph:
    """One Condition -> Action pair per TemplateRule, laid out in a simple
    vertical column. Independent pairs (no shared Operator) keep this
    deterministic and always structurally valid regardless of rule count."""
    nodes: list[BuilderNode] = []
    edges: list[BuilderEdge] = []

    for index, rule in enumerate(rules):
        condition_id = f"condition-{rule.id}"
        action_id = f"action-{rule.id}"
        y = index * 160.0

        nodes.append(
            BuilderNode(
                id=condition_id, type=NodeType.CONDITION, position=Position(x=0.0, y=y),
                name=rule.name,
                data=ConditionData(
                    field=rule.field, operator=ConditionOperator(rule.operator),
                    value=rule.value, data_type=ConditionDataType(rule.data_type),
                ),
            )
        )
        nodes.append(
            BuilderNode(
                id=action_id, type=NodeType.ACTION, position=Position(x=260.0, y=y),
                name=f"{rule.name} - Action",
                data=ActionData(
                    action_kind=ActionKind(rule.action_kind),
                    configuration=rule.action_config, priority=rule.priority,
                ),
            )
        )
        edges.append(
            BuilderEdge(id=f"edge-{rule.id}", source=condition_id, target=action_id)
        )

    return BuilderGraph(policy_version_id=policy_version_id, nodes=nodes, edges=edges)
