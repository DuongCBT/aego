from abc import ABC, abstractmethod

from domain.entities.builder import BuilderGraph


class BuilderRepository(ABC):
    """Builder canvases live in MongoDB (builder_documents), not PostgreSQL —
    one document per PolicyVersion, referenced from
    policy_versions.builder_document_id (docs/05-database/06-mongodb-schema.md)."""

    @abstractmethod
    async def get_by_policy_version(self, policy_version_id: str) -> BuilderGraph | None: ...

    @abstractmethod
    async def save(self, graph: BuilderGraph) -> str:
        """Creates the document if none exists for graph.policy_version_id,
        otherwise updates it in place. Returns the MongoDB document id."""
