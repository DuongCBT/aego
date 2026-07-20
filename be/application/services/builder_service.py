import uuid
from typing import Any

from domain.entities.audit_log import AuditLog
from domain.entities.builder import BuilderGraph
from domain.exceptions.errors import EntityNotFoundError, GraphValidationError, InvalidStateTransitionError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.builder_repository import BuilderRepository
from domain.repositories.policy_repository import PolicyRepository
from domain.repositories.policy_version_repository import PolicyVersionRepository
from domain.services.execution_graph_compiler import ExecutionGraph, compile_execution_graph
from domain.services.graph_parser import parse_graph, serialize_graph
from domain.services.graph_preview import GraphPreview, build_preview
from domain.services.graph_validator import ValidationResult, validate_graph


class BuilderService:
    """Owns the Builder canvas for a PolicyVersion — a React-Flow-shaped
    graph stored in MongoDB (docs/05-database/06-mongodb-schema.md), never
    inline in PostgreSQL. This service resolves and workspace-scopes the
    owning Policy/PolicyVersion, then delegates structural work (parsing,
    validation, compilation, preview) to the pure domain/services functions."""

    def __init__(
        self,
        policy_repository: PolicyRepository,
        policy_version_repository: PolicyVersionRepository,
        builder_repository: BuilderRepository,
        audit_log_repository: AuditLogRepository,
    ) -> None:
        self._policies = policy_repository
        self._versions = policy_version_repository
        self._builders = builder_repository
        self._audit_logs = audit_log_repository

    async def get_canvas(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID
    ) -> BuilderGraph:
        version = await self._require_version(workspace_id, policy_id, version_id)
        graph = await self._builders.get_by_policy_version(str(version.id))
        return graph or BuilderGraph(policy_version_id=str(version.id))

    async def save_canvas(
        self,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        version_id: uuid.UUID,
        actor_id: uuid.UUID,
        raw_graph: dict[str, Any],
    ) -> BuilderGraph:
        version = await self._require_version(workspace_id, policy_id, version_id)
        if not version.is_editable():
            raise InvalidStateTransitionError(
                f"Version {version.version_number} is {version.status.value}; "
                "only a Draft version's Builder can be edited"
            )

        graph = parse_graph(raw_graph, policy_version_id=str(version.id))
        result = validate_graph(graph)
        if not result.is_valid:
            raise GraphValidationError([f"{i.code}: {i.message}" for i in result.errors])

        document_id = await self._builders.save(graph)
        graph.document_id = document_id

        if version.builder_document_id != document_id:
            version.builder_document_id = document_id
            await self._versions.update(version)

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "PolicyVersion", version.id, "BUILDER_SAVED",
                {"nodeCount": len(graph.nodes), "edgeCount": len(graph.edges)},
            )
        )
        return graph

    async def validate_canvas(
        self,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        version_id: uuid.UUID,
        raw_graph: dict[str, Any] | None = None,
    ) -> ValidationResult:
        """Dry run: validates without saving. Pass raw_graph to check a
        candidate edit before committing it; omit to validate what is
        currently saved."""
        version = await self._require_version(workspace_id, policy_id, version_id)
        graph = (
            parse_graph(raw_graph, policy_version_id=str(version.id))
            if raw_graph is not None
            else await self.get_canvas(workspace_id, policy_id, version_id)
        )
        return validate_graph(graph)

    async def preview(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID
    ) -> GraphPreview:
        graph = await self.get_canvas(workspace_id, policy_id, version_id)
        return build_preview(graph)

    async def execution_graph(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID
    ) -> ExecutionGraph:
        graph = await self.get_canvas(workspace_id, policy_id, version_id)
        return compile_execution_graph(graph)

    async def export_json(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID
    ) -> dict[str, Any]:
        graph = await self.get_canvas(workspace_id, policy_id, version_id)
        return serialize_graph(graph)

    async def import_json(
        self,
        workspace_id: uuid.UUID,
        policy_id: uuid.UUID,
        version_id: uuid.UUID,
        actor_id: uuid.UUID,
        raw_graph: dict[str, Any],
    ) -> BuilderGraph:
        """Same rules as save_canvas (Draft-only, must validate) - the
        distinction is purely about intent: importing a foreign/portable
        JSON blob rather than the frontend's own live canvas state. Any
        policyVersionId embedded in raw_graph is ignored in favor of the
        current context, so an export from another policy can be imported
        without editing the file first."""
        graph = await self.save_canvas(workspace_id, policy_id, version_id, actor_id, raw_graph)
        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "PolicyVersion", version_id, "BUILDER_IMPORTED",
                {"nodeCount": len(graph.nodes), "edgeCount": len(graph.edges)},
            )
        )
        return graph

    async def submit(
        self, workspace_id: uuid.UUID, policy_id: uuid.UUID, version_id: uuid.UUID, actor_id: uuid.UUID
    ) -> BuilderGraph:
        """'Submit Builder changes' (builder.publish permission): validates
        the currently saved canvas, then moves the version Draft -> Review.
        Does not itself save new content - call save_canvas first."""
        graph = await self.get_canvas(workspace_id, policy_id, version_id)
        result = validate_graph(graph)
        if not result.is_valid:
            raise GraphValidationError([f"{i.code}: {i.message}" for i in result.errors])

        version = await self._require_version(workspace_id, policy_id, version_id)
        version.submit_for_review()
        await self._versions.update(version)
        await self._audit_logs.add(
            AuditLog.record(actor_id, "PolicyVersion", version.id, "VERSION_SUBMITTED", {})
        )
        return graph

    async def _require_version(self, workspace_id, policy_id, version_id):
        policy = await self._policies.get_by_id(workspace_id, policy_id)
        if policy is None or policy.is_deleted():
            raise EntityNotFoundError("Policy", str(policy_id))
        version = await self._versions.get_by_id(version_id)
        if version is None or version.policy_id != policy.id:
            raise EntityNotFoundError("PolicyVersion", str(version_id))
        return version
