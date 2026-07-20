import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from domain.services.audit_event_classifier import classify
from domain.value_objects.audit import AuditEventType, AuditStatus


@dataclass(slots=True)
class AuditLog:
    """Immutable audit record. Never updated or deleted once written
    (docs/07-security/03-audit-log.md §23). Fields map onto the doc's §7
    Audit Event structure: entity_type/entity_id ARE Resource Type/Resource
    ID (same concept, kept under their original name so ~20+ existing call
    sites don't need to rename anything)."""

    id: uuid.UUID
    user_id: uuid.UUID | None
    entity_type: str
    entity_id: uuid.UUID | None
    action: str
    created_at: datetime
    detail: dict[str, Any] = field(default_factory=dict)
    workspace_id: uuid.UUID | None = None
    session_id: str | None = None
    event_type: AuditEventType = AuditEventType.SYSTEM
    status: AuditStatus = AuditStatus.SUCCESS
    ip_address: str | None = None
    user_agent: str | None = None
    correlation_id: str | None = None

    @classmethod
    def record(
        cls,
        user_id: uuid.UUID | None,
        entity_type: str,
        entity_id: uuid.UUID | None,
        action: str,
        detail: dict[str, Any] | None = None,
        *,
        workspace_id: uuid.UUID | None = None,
        session_id: str | None = None,
        event_type: AuditEventType | None = None,
        status: AuditStatus = AuditStatus.SUCCESS,
        ip_address: str | None = None,
        user_agent: str | None = None,
        correlation_id: str | None = None,
    ) -> "AuditLog":
        """workspace_id/session_id/ip_address/user_agent/correlation_id are
        optional here because most call sites can't see the HTTP request
        (Clean Architecture keeps application services framework-agnostic);
        when left None, PostgresAuditLogRepository.add() fills them in from
        the current request context (infrastructure/observability/
        request_context.py) as a best-effort default. event_type defaults
        via audit_event_classifier.classify() when not given explicitly."""
        return cls(
            id=uuid.uuid4(),
            user_id=user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            created_at=datetime.now(timezone.utc),
            detail=detail or {},
            workspace_id=workspace_id,
            session_id=session_id,
            event_type=event_type or classify(entity_type, action),
            status=status,
            ip_address=ip_address,
            user_agent=user_agent,
            correlation_id=correlation_id,
        )
