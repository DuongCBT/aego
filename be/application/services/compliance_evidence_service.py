import uuid

from domain.entities.audit_log import AuditLog
from domain.entities.compliance import ComplianceEvidence
from domain.exceptions.errors import BusinessRuleViolationError, EntityNotFoundError
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.compliance_evidence_repository import ComplianceEvidenceRepository
from domain.repositories.file_storage import FileStorage
from domain.value_objects.compliance import EvidenceType

# docs/06-api/06-compliance-api.md §20: "Supported: PDF, DOCX, PNG, JPEG, ZIP"
_ALLOWED_CONTENT_TYPES = frozenset({
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "image/png",
    "image/jpeg",
    "application/zip",
    "application/x-zip-compressed",
})


class ComplianceEvidenceService:
    """Evidence upload/list/delete (docs §12, §19-20). Evidence is immutable
    after submission (§30: 'shall never... Modify Evidence after submission')
    — only soft-delete is exposed, never an update.

    Content-type/size are validated here; the docs' additional requirement
    that 'Evidence uploads shall be scanned and validated' (§31, malware
    scanning) has no scanning engine available in this codebase and is NOT
    implemented — flagged as an unverified gap, not silently skipped."""

    def __init__(
        self,
        evidence_repository: ComplianceEvidenceRepository,
        file_storage: FileStorage,
        audit_log_repository: AuditLogRepository,
        max_size_bytes: int,
    ) -> None:
        self._evidence = evidence_repository
        self._storage = file_storage
        self._audit_logs = audit_log_repository
        self._max_size_bytes = max_size_bytes

    async def upload_evidence(
        self,
        workspace_id: uuid.UUID,
        title: str,
        actor_id: uuid.UUID,
        *,
        assessment_id: uuid.UUID | None = None,
        description: str | None = None,
        file_name: str | None = None,
        content_type: str | None = None,
        content: bytes | None = None,
        evidence_type: EvidenceType = EvidenceType.MANUAL,
    ) -> ComplianceEvidence:
        storage_path: str | None = None
        size_bytes: int | None = None

        if content is not None:
            if len(content) > self._max_size_bytes:
                raise BusinessRuleViolationError(
                    f"Evidence file exceeds the {self._max_size_bytes} byte limit"
                )
            if content_type is not None and content_type not in _ALLOWED_CONTENT_TYPES:
                raise BusinessRuleViolationError(f"Unsupported evidence content type: {content_type}")
            stored = await self._storage.save(
                workspace_id=str(workspace_id), file_name=file_name or "evidence", content=content
            )
            storage_path = stored.storage_path
            size_bytes = stored.size_bytes

        evidence = ComplianceEvidence.create(
            workspace_id, title, evidence_type,
            assessment_id=assessment_id, description=description, file_name=file_name,
            content_type=content_type, size_bytes=size_bytes, storage_path=storage_path,
            created_by=actor_id,
        )
        await self._evidence.add(evidence)
        await self._audit_logs.add(
            AuditLog.record(actor_id, "ComplianceEvidence", evidence.id, "EVIDENCE_UPLOADED", {"title": title})
        )
        return evidence

    async def get_evidence(self, workspace_id: uuid.UUID, evidence_id: uuid.UUID) -> ComplianceEvidence:
        evidence = await self._evidence.get_by_id(workspace_id, evidence_id)
        if evidence is None or evidence.is_deleted():
            raise EntityNotFoundError("ComplianceEvidence", str(evidence_id))
        return evidence

    async def list_evidence(
        self, workspace_id: uuid.UUID, *, assessment_id: uuid.UUID | None = None,
        page: int = 0, size: int = 20,
    ) -> tuple[list[ComplianceEvidence], int]:
        return await self._evidence.list_by_workspace(
            workspace_id, assessment_id=assessment_id, page=page, size=size
        )

    async def delete_evidence(
        self, workspace_id: uuid.UUID, evidence_id: uuid.UUID, actor_id: uuid.UUID
    ) -> None:
        evidence = await self.get_evidence(workspace_id, evidence_id)
        evidence.soft_delete(actor_id)
        await self._evidence.update(evidence)
        if evidence.storage_path:
            await self._storage.delete(evidence.storage_path)
        await self._audit_logs.add(
            AuditLog.record(actor_id, "ComplianceEvidence", evidence.id, "EVIDENCE_DELETED", {})
        )
