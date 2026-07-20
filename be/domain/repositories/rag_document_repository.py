import uuid
from abc import ABC, abstractmethod

from domain.entities.rag import RagDocument
from domain.value_objects.rag import RagDocumentStatus, RagSourceType


class RagDocumentRepository(ABC):
    @abstractmethod
    async def get_by_id(self, document_id: uuid.UUID) -> RagDocument | None: ...

    @abstractmethod
    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        source_type: RagSourceType | None = None,
        framework_id: uuid.UUID | None = None,
        status: RagDocumentStatus | None = None,
        keyword: str | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[RagDocument], int]:
        """Includes both this workspace's own documents AND the shared
        global corpus (workspace_id IS NULL), per docs §19/§28."""

    @abstractmethod
    async def add(self, document: RagDocument) -> None: ...

    @abstractmethod
    async def update(self, document: RagDocument) -> None: ...
