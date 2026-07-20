import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from domain.exceptions.errors import InvalidStateTransitionError
from domain.value_objects.file import (
    FileAccessLevel,
    FileCategory,
    FileOcrStatus,
    FilePrincipalType,
    FileScanStatus,
)


@dataclass(slots=True)
class FileVersion:
    """Immutable per-upload snapshot: content, Virus Scan state, and OCR/
    text-extraction state. A new upload to an existing FileAsset always
    creates a new FileVersion row rather than mutating an old one, mirroring
    PolicyVersion's immutability elsewhere in the codebase."""

    id: uuid.UUID
    file_id: uuid.UUID
    version_number: int
    storage_path: str
    original_file_name: str
    content_type: str | None
    size_bytes: int
    checksum_sha256: str
    scan_status: FileScanStatus
    scan_engine: str | None
    scan_error: str | None
    scanned_at: datetime | None
    ocr_status: FileOcrStatus
    ocr_engine: str | None
    ocr_text: str | None
    ocr_error: str | None
    created_at: datetime
    created_by: uuid.UUID | None

    @classmethod
    def create(
        cls,
        file_id: uuid.UUID,
        version_number: int,
        storage_path: str,
        original_file_name: str,
        content_type: str | None,
        size_bytes: int,
        checksum_sha256: str,
        created_by: uuid.UUID | None,
    ) -> "FileVersion":
        return cls(
            id=uuid.uuid4(), file_id=file_id, version_number=version_number,
            storage_path=storage_path, original_file_name=original_file_name,
            content_type=content_type, size_bytes=size_bytes, checksum_sha256=checksum_sha256,
            scan_status=FileScanStatus.PENDING, scan_engine=None, scan_error=None, scanned_at=None,
            ocr_status=FileOcrStatus.NOT_APPLICABLE, ocr_engine=None, ocr_text=None, ocr_error=None,
            created_at=datetime.now(timezone.utc), created_by=created_by,
        )

    # -- Virus Scan ----------------------------------------------------

    def mark_clean(self, engine: str) -> None:
        self._require_scan_pending()
        self.scan_status = FileScanStatus.CLEAN
        self.scan_engine = engine
        self.scan_error = None
        self.scanned_at = datetime.now(timezone.utc)

    def mark_infected(self, engine: str, signature: str) -> None:
        self._require_scan_pending()
        self.scan_status = FileScanStatus.INFECTED
        self.scan_engine = engine
        self.scan_error = signature
        self.scanned_at = datetime.now(timezone.utc)

    def mark_scan_failed(self, engine: str, error: str) -> None:
        self._require_scan_pending()
        self.scan_status = FileScanStatus.SCAN_FAILED
        self.scan_engine = engine
        self.scan_error = error
        self.scanned_at = datetime.now(timezone.utc)

    def _require_scan_pending(self) -> None:
        if self.scan_status != FileScanStatus.PENDING:
            raise InvalidStateTransitionError(
                f"File version already scanned (status={self.scan_status})"
            )

    def is_downloadable(self) -> bool:
        return self.scan_status == FileScanStatus.CLEAN

    # -- OCR / text extraction --------------------------------------------

    def start_ocr(self) -> None:
        self.ocr_status = FileOcrStatus.PENDING

    def complete_ocr(self, engine: str, text: str) -> None:
        self.ocr_status = FileOcrStatus.COMPLETED
        self.ocr_engine = engine
        self.ocr_text = text
        self.ocr_error = None

    def fail_ocr(self, engine: str, error: str) -> None:
        self.ocr_status = FileOcrStatus.FAILED
        self.ocr_engine = engine
        self.ocr_error = error


@dataclass(slots=True)
class FileAsset:
    """Stable file identity (docs §17). Content/scan/OCR state lives on
    FileVersion; this row is metadata + the pointer to the current version."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    file_name: str
    category: FileCategory
    is_shared: bool
    current_version_id: uuid.UUID | None
    tags: list[str]
    metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    created_by: uuid.UUID | None
    updated_by: uuid.UUID | None
    deleted_at: datetime | None = None
    deleted_by: uuid.UUID | None = None

    @classmethod
    def create(
        cls,
        workspace_id: uuid.UUID,
        file_name: str,
        category: FileCategory,
        *,
        is_shared: bool = True,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        created_by: uuid.UUID | None = None,
    ) -> "FileAsset":
        now = datetime.now(timezone.utc)
        return cls(
            id=uuid.uuid4(), workspace_id=workspace_id, file_name=file_name, category=category,
            is_shared=is_shared, current_version_id=None, tags=tags or [], metadata=metadata or {},
            created_at=now, updated_at=now, created_by=created_by, updated_by=created_by,
        )

    def set_current_version(self, version_id: uuid.UUID, actor_id: uuid.UUID | None) -> None:
        self.current_version_id = version_id
        self.updated_by = actor_id
        self.updated_at = datetime.now(timezone.utc)

    def update_metadata(
        self, *, tags: list[str] | None = None, metadata: dict[str, Any] | None = None,
        actor_id: uuid.UUID | None = None,
    ) -> None:
        if tags is not None:
            self.tags = tags
        if metadata is not None:
            self.metadata = metadata
        self.updated_by = actor_id
        self.updated_at = datetime.now(timezone.utc)

    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    def soft_delete(self, actor_id: uuid.UUID | None) -> None:
        self.deleted_at = datetime.now(timezone.utc)
        self.deleted_by = actor_id


@dataclass(slots=True, frozen=True)
class FilePermissionGrant:
    """One ACL entry (docs bullet 'Permission'). Only consulted when the
    owning FileAsset.is_shared is False - shared files are readable by any
    workspace member holding the coarse file.read RBAC permission."""

    id: uuid.UUID
    file_id: uuid.UUID
    principal_type: FilePrincipalType
    principal_id: uuid.UUID
    access_level: FileAccessLevel
    granted_by: uuid.UUID | None
    granted_at: datetime

    @classmethod
    def grant(
        cls,
        file_id: uuid.UUID,
        principal_type: FilePrincipalType,
        principal_id: uuid.UUID,
        access_level: FileAccessLevel,
        granted_by: uuid.UUID | None,
    ) -> "FilePermissionGrant":
        return cls(
            id=uuid.uuid4(), file_id=file_id, principal_type=principal_type,
            principal_id=principal_id, access_level=access_level, granted_by=granted_by,
            granted_at=datetime.now(timezone.utc),
        )
