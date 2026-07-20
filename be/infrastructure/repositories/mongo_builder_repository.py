from datetime import datetime, timezone

from domain.entities.builder import BuilderGraph
from domain.repositories.builder_repository import BuilderRepository
from domain.services.graph_parser import parse_graph, serialize_graph
from infrastructure.database.mongodb.documents.builder_document import BuilderDocument


class MongoBuilderRepository(BuilderRepository):
    async def get_by_policy_version(self, policy_version_id: str) -> BuilderGraph | None:
        document = await BuilderDocument.find_one(
            BuilderDocument.policy_version_id == policy_version_id
        )
        if document is None:
            return None

        graph = parse_graph(
            {
                "policyVersionId": document.policy_version_id,
                "schemaVersion": document.schema_version,
                "nodes": document.nodes,
                "edges": document.edges,
                "viewport": document.viewport,
            }
        )
        graph.document_id = str(document.id)
        graph.updated_at = document.updated_at
        return graph

    async def save(self, graph: BuilderGraph) -> str:
        serialized = serialize_graph(graph)
        now = datetime.now(timezone.utc)

        existing = await BuilderDocument.find_one(
            BuilderDocument.policy_version_id == graph.policy_version_id
        )
        if existing is not None:
            existing.schema_version = graph.schema_version
            existing.nodes = serialized["nodes"]
            existing.edges = serialized["edges"]
            existing.viewport = serialized["viewport"]
            existing.updated_at = now
            await existing.save()
            return str(existing.id)

        document = BuilderDocument(
            schema_version=graph.schema_version,
            policy_version_id=graph.policy_version_id,
            nodes=serialized["nodes"],
            edges=serialized["edges"],
            viewport=serialized["viewport"],
            updated_at=now,
        )
        await document.insert()
        return str(document.id)
