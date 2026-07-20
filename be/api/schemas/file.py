import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from domain.value_objects.file import FileAccessLevel, FileCategory, FileOcrStatus, FilePrincipalType, FileScanStatus


class FileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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


class FileListResponse(BaseModel):
    items: list[FileResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int


class FileVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    file_id: uuid.UUID
    version_number: int
    original_file_name: str
    content_type: str | None
    size_bytes: int
    checksum_sha256: str
    scan_status: FileScanStatus
    scan_error: str | None
    ocr_status: FileOcrStatus
    has_ocr_text: bool
    created_at: datetime

    @classmethod
    def from_entity(cls, version) -> "FileVersionResponse":
        return cls(
            id=version.id, file_id=version.file_id, version_number=version.version_number,
            original_file_name=version.original_file_name, content_type=version.content_type,
            size_bytes=version.size_bytes, checksum_sha256=version.checksum_sha256,
            scan_status=version.scan_status, scan_error=version.scan_error,
            ocr_status=version.ocr_status, has_ocr_text=bool(version.ocr_text),
            created_at=version.created_at,
        )


class FileVersionDetailResponse(FileVersionResponse):
    ocr_text: str | None

    @classmethod
    def from_entity_with_text(cls, version) -> "FileVersionDetailResponse":
        base = FileVersionResponse.from_entity(version)
        return cls(**base.model_dump(), ocr_text=version.ocr_text)


class UploadFileResponse(BaseModel):
    file: FileResponse
    version: FileVersionResponse
    processing_scheduled: bool


class UpdateFileMetadataRequest(BaseModel):
    tags: list[str] | None = None
    metadata: dict[str, Any] | None = None


class GrantPermissionRequest(BaseModel):
    principal_type: FilePrincipalType = Field(alias="principalType")
    principal_id: uuid.UUID = Field(alias="principalId")
    access_level: FileAccessLevel = Field(alias="accessLevel")

    model_config = ConfigDict(populate_by_name=True)


class FilePermissionGrantResponse(BaseModel):
    id: uuid.UUID
    file_id: uuid.UUID
    principal_type: FilePrincipalType
    principal_id: uuid.UUID
    access_level: FileAccessLevel
    granted_at: datetime

    @classmethod
    def from_entity(cls, grant) -> "FilePermissionGrantResponse":
        return cls(
            id=grant.id, file_id=grant.file_id, principal_type=grant.principal_type,
            principal_id=grant.principal_id, access_level=grant.access_level, granted_at=grant.granted_at,
        )
