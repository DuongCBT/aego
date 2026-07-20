from enum import StrEnum


class FileCategory(StrEnum):
    ATTACHMENT = "ATTACHMENT"
    EVIDENCE = "EVIDENCE"
    RAG_DOCUMENT = "RAG_DOCUMENT"
    EXPORT = "EXPORT"
    AVATAR = "AVATAR"
    OTHER = "OTHER"


class FileScanStatus(StrEnum):
    """Virus Scan pipeline state (docs/07-security/01-security-model.md §17
    'Uploaded files must be: Virus scanned'). Download is blocked unless
    CLEAN - see domain/services/file_access.py."""

    PENDING = "PENDING"
    CLEAN = "CLEAN"
    INFECTED = "INFECTED"
    SCAN_FAILED = "SCAN_FAILED"


class FileOcrStatus(StrEnum):
    """OCR / text-extraction pipeline state. NOT_APPLICABLE covers file
    types this module doesn't attempt to extract text from at all."""

    NOT_APPLICABLE = "NOT_APPLICABLE"
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class FilePrincipalType(StrEnum):
    USER = "USER"
    ROLE = "ROLE"


class FileAccessLevel(StrEnum):
    READ = "READ"
    WRITE = "WRITE"
    OWNER = "OWNER"
