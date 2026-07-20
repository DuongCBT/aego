import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from domain.exceptions.errors import InvalidStateTransitionError
from domain.value_objects.rag import RagDocumentStatus, RagIndexingStatus, RagSourceType


@dataclass(slots=True)
class RagDocument:
    """A logical knowledge source (docs/08-ai/04-rag-design.md §28). Content
    itself never lives here - chunks (RagChunk) hold the extracted text and
    embeddings; this row is metadata + pipeline state. workspace_id=None
    marks the shared/global regulatory corpus visible to every tenant
    (docs §19 workspace isolation; enforced at the repository query level,
    never by filtering in application code)."""

    id: uuid.UUID
    workspace_id: uuid.UUID | None
    title: str
    source_type: RagSourceType
    framework_id: uuid.UUID | None
    language: str
    document_version: int
    status: RagDocumentStatus
    tags: list[str]
    metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    created_by: uuid.UUID | None
    supersedes_document_id: uuid.UUID | None
    indexing_status: RagIndexingStatus
    indexing_error: str | None
    original_file_name: str | None
    original_content_type: str | None
    original_storage_path: str | None

    @classmethod
    def create(
        cls,
        workspace_id: uuid.UUID | None,
        title: str,
        source_type: RagSourceType,
        *,
        framework_id: uuid.UUID | None = None,
        language: str = "en",
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        created_by: uuid.UUID | None = None,
        supersedes_document_id: uuid.UUID | None = None,
        document_version: int = 1,
        original_file_name: str | None = None,
        original_content_type: str | None = None,
        original_storage_path: str | None = None,
    ) -> "RagDocument":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(), workspace_id=workspace_id, title=title, source_type=source_type,
            framework_id=framework_id, language=language, document_version=document_version,
            status=RagDocumentStatus.ACTIVE, tags=tags or [], metadata=metadata or {},
            created_at=now, updated_at=now, created_by=created_by,
            supersedes_document_id=supersedes_document_id,
            indexing_status=RagIndexingStatus.PENDING, indexing_error=None,
            original_file_name=original_file_name, original_content_type=original_content_type,
            original_storage_path=original_storage_path,
        )

    # -- Background indexing pipeline (docs §6, §24) -----------------------

    def start_chunking(self) -> None:
        """COMPLETED is a valid starting point too: re-indexing (docs §25
        embedding rebuild) restarts the pipeline on an already-indexed
        document, it isn't a one-shot transition."""
        self._transition_indexing(
            {RagIndexingStatus.PENDING, RagIndexingStatus.FAILED, RagIndexingStatus.COMPLETED},
            RagIndexingStatus.CHUNKING,
        )

    def start_embedding(self) -> None:
        self._transition_indexing({RagIndexingStatus.CHUNKING}, RagIndexingStatus.EMBEDDING)

    def complete_indexing(self) -> None:
        self._transition_indexing({RagIndexingStatus.EMBEDDING}, RagIndexingStatus.COMPLETED)
        self.indexing_error = None
        self.updated_at = datetime.now(timezone.utc)

    def fail_indexing(self, error: str) -> None:
        self.indexing_status = RagIndexingStatus.FAILED
        self.indexing_error = error
        self.updated_at = datetime.now(timezone.utc)

    def _transition_indexing(
        self, allowed_from: set[RagIndexingStatus], target: RagIndexingStatus
    ) -> None:
        if self.indexing_status not in allowed_from:
            raise InvalidStateTransitionError(
                f"RagDocument indexing cannot move from {self.indexing_status} to {target}"
            )
        self.indexing_status = target
        self.updated_at = datetime.now(timezone.utc)

    # -- Versioning (docs §25) ----------------------------------------------

    def supersede(self) -> None:
        """Marked when a newer document_version replaces this one. History
        is kept (row is never deleted), matching the immutability pattern
        used for PolicyVersion/ComplianceTemplate elsewhere."""
        if self.status != RagDocumentStatus.ACTIVE:
            raise InvalidStateTransitionError(f"RagDocument cannot be superseded from {self.status}")
        self.status = RagDocumentStatus.SUPERSEDED
        self.updated_at = datetime.now(timezone.utc)

    def soft_delete(self) -> None:
        self.status = RagDocumentStatus.DELETED
        self.updated_at = datetime.now(timezone.utc)

    def is_active(self) -> bool:
        return self.status == RagDocumentStatus.ACTIVE

    def is_ready(self) -> bool:
        return self.indexing_status == RagIndexingStatus.COMPLETED


@dataclass(slots=True, frozen=True)
class RagChunk:
    """One embeddable unit of a RagDocument (docs §9, §28). Immutable: a
    re-index (chunk or embedding version bump) deletes and recreates chunk
    rows rather than mutating them, so chunk content and its embedding
    always agree with each other."""

    id: uuid.UUID
    document_id: uuid.UUID
    workspace_id: uuid.UUID | None
    chunk_index: int
    content: str
    token_count: int
    embedding: list[float] | None
    embedding_model: str
    embedding_version: int
    created_at: datetime

    @classmethod
    def create(
        cls,
        document_id: uuid.UUID,
        workspace_id: uuid.UUID | None,
        chunk_index: int,
        content: str,
        token_count: int,
        embedding_model: str,
        *,
        embedding: list[float] | None = None,
        embedding_version: int = 1,
    ) -> "RagChunk":
        return cls(
            id=uuid.uuid4(), document_id=document_id, workspace_id=workspace_id,
            chunk_index=chunk_index, content=content, token_count=token_count,
            embedding=embedding, embedding_model=embedding_model,
            embedding_version=embedding_version, created_at=datetime.now(timezone.utc),
        )

    def with_embedding(self, embedding: list[float]) -> "RagChunk":
        return RagChunk(
            id=self.id, document_id=self.document_id, workspace_id=self.workspace_id,
            chunk_index=self.chunk_index, content=self.content, token_count=self.token_count,
            embedding=embedding, embedding_model=self.embedding_model,
            embedding_version=self.embedding_version, created_at=self.created_at,
        )
