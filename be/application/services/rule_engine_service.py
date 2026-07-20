import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.builder import BuilderGraph
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.builder_repository import BuilderRepository
from domain.repositories.dictionary_provider import DictionaryProvider
from domain.repositories.policy_repository import PolicyRepository
from domain.repositories.policy_version_repository import PolicyVersionRepository
from domain.services.execution_graph_compiler import compile_execution_graph
from domain.services.rule_matchers import Event
from domain.services.rule_simulator import SimulationReport, simulate

_MAX_SIMULATION_EVENTS = 50


class RuleEngineService:
    """Workspace-scoped entry point to the Rule Engine: resolves which
    BuilderGraph a request is about, then delegates the actual logic to the
    pure domain/services functions (evaluation_engine, conflict_detector,
    rule_simulator)."""

    def __init__(
        self,
        policy_repository: PolicyRepository,
        policy_version_repository: PolicyVersionRepository,
        builder_repository: BuilderRepository,
        dictionary_provider: DictionaryProvider,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._policies = policy_repository
        self._versions = policy_version_repository
        self._builders = builder_repository
        self._dictionaries = dictionary_provider
        self._audit_logs = audit_log_repository

    async def simulate(
        self,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        version_id: uuid.UUID,
        actor_id: uuid.UUID,
        events: list[Event],
    ) -> SimulationReport:
        if not events:
            raise BusinessRuleViolationError("At least one event is required")
        if len(events) > _MAX_SIMULATION_EVENTS:
            raise BusinessRuleViolationError(
                f"At most {_MAX_SIMULATION_EVENTS} events per simulation run"
            )

        version = await self._require_version(workspace_id, policy_id, version_id)
        graph = await self._builders.get_by_policy_version(
            str(version.id)
        ) or BuilderGraph(policy_version_id=str(version.id))

        execution_graph = compile_execution_graph(graph)  # raises GraphValidationError if invalid
        report = await simulate(graph, execution_graph, events, self._dictionaries)

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "PolicyVersion", version.id, "SIMULATION_RUN",
                {"eventCount": len(events), "conflictCount": report.events_with_conflicts},
            )
        )
        return report

    async def _require_version(self, workspace_id, policy_id, version_id):
        policy = await self._policies.get_by_id(workspace_id, policy_id)
        if policy is None or policy.is_deleted():
            raise EntityNotFoundError("Policy", str(policy_id))
        version = await self._versions.get_by_id(version_id)
        if version is None or version.policy_id != policy.id:
            raise EntityNotFoundError("PolicyVersion", str(version_id))
        return version
