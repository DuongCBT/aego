from enum import StrEnum


class AuditEventType(StrEnum):
    """docs/07-security/03-audit-log.md §8."""

    AUTHENTICATION = "AUTHENTICATION"
    AUTHORIZATION = "AUTHORIZATION"
    POLICY = "POLICY"
    VERSION = "VERSION"
    BUILDER = "BUILDER"
    AI = "AI"
    COMPLIANCE = "COMPLIANCE"
    SECURITY = "SECURITY"
    ADMINISTRATION = "ADMINISTRATION"
    SYSTEM = "SYSTEM"


class AuditStatus(StrEnum):
    """docs/07-security/03-audit-log.md §11."""

    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    DENIED = "DENIED"
    CANCELLED = "CANCELLED"
