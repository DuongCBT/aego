import uuid
from typing import Any

from domain.entities.audit_log import AuditLog
from domain.entities.rag import RagDocument
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.file_storage import FileStorage
from domain.repositories.rag_document_repository import RagDocumentRepository
from domain.repositories.text_extractor import TextExtractor
from domain.value_objects.rag import RagSourceType


class RagIngestionService:
    """Document Upload + the upload half of Versioning (docs/08-ai/04-rag-
    design.md §6, §25). Only handles: validate -> store original file ->
    extract text -> create the RagDocument row -> (if superseding) retire
    the previous version. Chunking/Embedding/Vector Storage are a separate
    concern owned by RagIndexingService, invoked as a background task by the
    caller (docs §6 pipeline is sequential, but nothing requires it to run
    synchronously inside the HTTP request - see docs §29 'Background
    Indexing')."""

    def __init__(
        self,
        document_repository: RagDocumentRepository,
        file_storage: FileStorage,
        text_extractor: TextExtractor,
        audit_log_repository: AuditLogRepository,
        *,
        max_upload_size_bytes: int,
    ) -> None:
        self._documents = document_repository
        self._storage = file_storage
        self._extractor = text_extractor
        self._audit_logs = audit_log_repository
        self._max_upload_size_bytes = max_upload_size_bytes

    async def upload_document(
        self,
        *,
        workspace_id: uuid.UUID | None,
        title: str,
        source_type: RagSourceType,
        actor_id: uuid.UUID,
        framework_id: uuid.UUID | None = None,
        language: str = "en",
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        file_name: str | None = None,
        content_type: str | None = None,
        content: bytes | None = None,
        raw_text: str | None = None,
        supersedes_document_id: uuid.UUID | None = None,
    ) -> tuple[RagDocument, str]:
        """Returns (document, extracted_text) - the caller schedules
        RagIndexingService.index_document(document.id, extracted_text, ...)
        as a background task; this method never blocks on chunking/embedding."""
        if content is None and raw_text is None:
            raise BusinessRuleViolationError("Either a file (content) or raw_text must be provided")

        previous: RagDocument | None = None
        document_version = 1
        if supersedes_document_id is not None:
            previous = await self._documents.get_by_id(supersedes_document_id)
            if previous is None or previous.workspace_id != workspace_id:
                raise EntityNotFoundError("RagDocument", str(supersedes_document_id))
            document_version = previous.document_version + 1

        storage_path: str | None = None
        if content is not None:
            if len(content) > self._max_upload_size_bytes:
                raise BusinessRuleViolationError(
                    f"Document exceeds the {self._max_upload_size_bytes} byte upload limit"
                )
            text = self._extractor.extract(file_name=file_name or title, content=content)
            stored = await self._storage.save(
                workspace_id=str(workspace_id), file_name=file_name or title, content=content
            )
            storage_path = stored.storage_path
        else:
            text = raw_text  # type: ignore[assignment]

        document = RagDocument.create(
            workspace_id, title, source_type, framework_id=framework_id, language=language,
            tags=tags, metadata=metadata, created_by=actor_id,
            supersedes_document_id=supersedes_document_id, document_version=document_version,
            original_file_name=file_name, original_content_type=content_type,
            original_storage_path=storage_path,
        )
        await self._documents.add(document)

        if previous is not None:
            previous.supersede()
            await self._documents.update(previous)

        await self._audit_logs.add(
            AuditLog.record(
                actor_id, "RagDocument", document.id, "RAG_DOCUMENT_UPLOADED",
                {"title": title, "sourceType": source_type.value, "documentVersion": document_version},
            )
        )
        return document, text

    async def delete_document(
        self, workspace_id: uuid.UUID, document_id: uuid.UUID, actor_id: uuid.UUID
    ) -> None:
        document = await self._require_document(workspace_id, document_id)
        document.soft_delete()
        await self._documents.update(document)
        await self._audit_logs.add(
            AuditLog.record(actor_id, "RagDocument", document.id, "RAG_DOCUMENT_DELETED", {})
        )

    async def get_document(self, workspace_id: uuid.UUID, document_id: uuid.UUID) -> RagDocument:
        return await self._require_document(workspace_id, document_id)

    async def _require_document(self, workspace_id: uuid.UUID, document_id: uuid.UUID) -> RagDocument:
        document = await self._documents.get_by_id(document_id)
        if document is None or (document.workspace_id is not None and document.workspace_id != workspace_id):
            raise EntityNotFoundError("RagDocument", str(document_id))
        return document
