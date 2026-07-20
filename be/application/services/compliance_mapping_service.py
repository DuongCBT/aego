import uuid
from decimal import Decimal

from domain.entities.audit_log import AuditLog
from domain.entities.compliance import PolicyComplianceMapping
from domain.exceptions.errors import EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.compliance_reference_repository import (
    ComplianceArticleRepository,
    ComplianceFrameworkRepository,
)
from domain.repositories.policy_compliance_repository import PolicyComplianceRepository
from domain.repositories.policy_repository import PolicyRepository
from domain.repositories.policy_version_repository import PolicyVersionRepository
from domain.services.compliance_mapping import MappingTraceEntry, build_traceability
from domain.value_objects.compliance import ComplianceStatus


class ComplianceMappingService:
    """Owns the Policy <-> Requirement mapping (policy_compliance table,
    docs/03-domain/03-compliance-domain.md §9 'Compliance Mapping'). Recording
    is append-only: a new analysis inserts a fresh row rather than editing
    history, mirroring PolicyVersion immutability elsewhere in the codebase.

    'Create Mapping' has no dedicated RBAC code in docs/07-security/02-rbac.md
    §11 — this reuses compliance.assessment.create, the closest documented
    permission for producing new compliance evaluation data (same reuse
    pattern as ai.gap standing in for Recommendation in the AI module)."""

    def __init__(
        self,
        mapping_repository: PolicyComplianceRepository,
        article_repository: ComplianceArticleRepository,
        framework_repository: ComplianceFrameworkRepository,
        policy_repository: PolicyRepository,
        policy_version_repository: PolicyVersionRepository,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._mappings = mapping_repository
        self._articles = article_repository
        self._frameworks = framework_repository
        self._policies = policy_repository
        self._versions = policy_version_repository
        self._audit_logs = audit_log_repository

    async def record_mapping(
        self,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        policy_version_id: uuid.UUID,
        article_id: uuid.UUID,
        status: ComplianceStatus,
        actor_id: uuid.UUID,
        *,
        confidence: Decimal | None = None,
        recommendation: str | None = None,
    ) -> PolicyComplianceMapping:
        policy = await self._policies.get_by_id(workspace_id, policy_id)
        if policy is None or policy.is_deleted():
            raise EntityNotFoundError("Policy", str(policy_id))
        version = await self._versions.get_by_id(policy_version_id)
        if version is None or version.policy_id != policy_id:
            raise EntityNotFoundError("PolicyVersion", str(policy_version_id))
        article = await self._articles.get_by_id(article_id)
        if article is None:
            raise EntityNotFoundError("ComplianceRequirement", str(article_id))

        mapping = PolicyComplianceMapping.create(
            policy_version_id=policy_version_id,
            compliance_article_id=article_id,
            status=status,
            confidence=confidence,
            recommendation=recommendation,
            created_by=actor_id,
        )
        await self._mappings.add(mapping)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "PolicyVersion", policy_version_id, "COMPLIANCE_MAPPING_RECORDED",
                {"articleId": str(article_id), "status": status.value},
            )
        )
        return mapping

    async def list_policy_version_mappings(
        self, policy_version_id: uuid.UUID
    ) -> list[PolicyComplianceMapping]:
        return await self._mappings.list_by_policy_version(policy_version_id)

    async def get_policy_traceability(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID
    ) -> list[MappingTraceEntry]:
        """docs/06-api/06-compliance-api.md §13/§23: Policy -> Requirement ->
        Regulation, across every version of the policy."""
        policy = await self._policies.get_by_id(workspace_id, policy_id)
        if policy is None or policy.is_deleted():
            raise EntityNotFoundError("Policy", str(policy_id))

        versions = await self._versions.list_by_policy(policy_id)
        mappings: list[PolicyComplianceMapping] = []
        for version in versions:
            mappings.extend(await self._mappings.list_by_policy_version(version.id))
        if not mappings:
            return []

        article_ids = list({mapping.compliance_article_id for mapping in mappings})
        articles = await self._articles.list_by_ids(article_ids)
        articles_by_id = {article.id: article for article in articles}

        framework_ids = {article.framework_id for article in articles}
        frameworks_by_id = {}
        for framework_id in framework_ids:
            framework = await self._frameworks.get_by_id(framework_id)
            if framework is not None:
                frameworks_by_id[framework_id] = framework

        return build_traceability(mappings, articles_by_id, frameworks_by_id)
