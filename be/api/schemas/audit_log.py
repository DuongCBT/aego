import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from domain.value_objects.audit import AuditEventType, AuditStatus


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "3f2a1c9e-4b7d-4e2a-9c1a-8f6e2d5b7a10",
                "user_id": "1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c5d",
                "workspace_id": "8a1b2c3d-4e5f-4a6b-9c7d-1e2f3a4b5c6d",
                "session_id": "9f8e7d6c5b4a",
                "entity_type": "Policy",
                "entity_id": "3f2a1c9e-4b7d-4e2a-9c1a-8f6e2d5b7a10",
                "action": "POLICY_ACTIVATED",
                "event_type": "POLICY",
                "status": "SUCCESS",
                "detail": {"previousStatus": "APPROVED"},
                "ip_address": "203.0.113.42",
                "user_agent": "Mozilla/5.0",
                "correlation_id": "req-7c1e2a3b",
                "created_at": "2026-07-13T08:15:00Z",
            }
        },
    )

    id: uuid.UUID
    user_id: uuid.UUID | None
    workspace_id: uuid.UUID | None
    session_id: str | None
    entity_type: str
    entity_id: uuid.UUID | None
    action: str
    event_type: AuditEventType
    status: AuditStatus
    detail: dict[str, Any]
    ip_address: str | None
    user_agent: str | None
    correlation_id: str | None
    created_at: datetime


class AuditLogListResponse(BaseModel):
    items: list[AuditLogResponse]
    page: int
    size: int
    total_elements: int
    total_pages: int


class RetentionPolicyEntry(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"event_type": "AUTHENTICATION", "retention_days": 730, "permanent": False}}
    )

    event_type: AuditEventType
    retention_days: int | None
    permanent: bool


class RetentionPolicyResponse(BaseModel):
    entries: list[RetentionPolicyEntry]


class RetentionCategoryResult(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "event_type": "AUTHENTICATION",
                "archived_count": 214,
                "archive_paths": ["8a1b2c3d.../audit-archive-authentication-20260713T080000-a1b2c3d4.json"],
            }
        }
    )

    event_type: str
    archived_count: int
    archive_paths: list[str]


class RetentionPurgeResponse(BaseModel):
    categories: list[RetentionCategoryResult]
    total_archived: int
