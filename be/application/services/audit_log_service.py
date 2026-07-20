import uuid
from datetime import datetime

from domain.entities.audit_log import AuditLog
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.value_objects.audit import AuditEventType, AuditStatus

# Activity view presets: docs/07-security/03-audit-log.md has no separate
# data model for "User Activity" / "Policy Activity" / "AI Activity" - they
# are the same Audit Log filtered by event_type, bundled as dedicated
# methods/endpoints for a better UX than making callers assemble the
# event_types list themselves each time.
_USER_ACTIVITY_EVENT_TYPES = (AuditEventType.AUTHENTICATION, AuditEventType.AUTHORIZATION)
_POLICY_ACTIVITY_EVENT_TYPES = (AuditEventType.POLICY, AuditEventType.VERSION, AuditEventType.BUILDER)

_EXPORT_PAGE_SIZE = 500


class AuditLogService:
    def __init__(self, audit_log_repository: AuditLogRepository) -> None:
        self._audit_logs = audit_log_repository

    async def list_audit_logs(
        self,
        workspace_id: uuid.UUID,
        *,
        entity_type: str | None = None,
        event_type: AuditEventType | None = None,
        status: AuditStatus | None = None,
        user_id: uuid.UUID | None = None,
        correlation_id: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        """Search and Reporting filters per docs/07-security/03-audit-log.md §25."""
        return await self._audit_logs.list_by_workspace(
            workspace_id, entity_type=entity_type, event_type=event_type, status=status,
            user_id=user_id, correlation_id=correlation_id, date_from=date_from, date_to=date_to,
            page=page, size=size,
        )

    async def get_user_activity(
        self,
        workspace_id: uuid.UUID,
        *,
        status: AuditStatus | None = None,
        user_id: uuid.UUID | None = None,
        correlation_id: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        """Login/logout/session and permission-denial events."""
        return await self._audit_logs.list_by_workspace(
            workspace_id, event_types=_USER_ACTIVITY_EVENT_TYPES, status=status, user_id=user_id,
            correlation_id=correlation_id, date_from=date_from, date_to=date_to, page=page, size=size,
        )

    async def get_policy_activity(
        self,
        workspace_id: uuid.UUID,
        *,
        entity_type: str | None = None,
        status: AuditStatus | None = None,
        user_id: uuid.UUID | None = None,
        correlation_id: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        """Policy lifecycle, version, and builder-graph events. `entity_type`
        narrows further (e.g. "Policy" only, excluding Version/Builder)."""
        return await self._audit_logs.list_by_workspace(
            workspace_id, entity_type=entity_type, event_types=_POLICY_ACTIVITY_EVENT_TYPES, status=status,
            user_id=user_id, correlation_id=correlation_id, date_from=date_from, date_to=date_to,
            page=page, size=size,
        )

    async def get_ai_activity(
        self,
        workspace_id: uuid.UUID,
        *,
        status: AuditStatus | None = None,
        user_id: uuid.UUID | None = None,
        correlation_id: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        """AI chat/generation/RAG events."""
        return await self._audit_logs.list_by_workspace(
            workspace_id, event_type=AuditEventType.AI, status=status, user_id=user_id,
            correlation_id=correlation_id, date_from=date_from, date_to=date_to, page=page, size=size,
        )

    async def export_audit_logs(
        self,
        workspace_id: uuid.UUID,
        *,
        entity_type: str | None = None,
        event_type: AuditEventType | None = None,
        status: AuditStatus | None = None,
        user_id: uuid.UUID | None = None,
        correlation_id: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        max_rows: int = 10_000,
    ) -> list[AuditLog]:
        """JSON export per docs/07-security/03-audit-log.md §25 ("Reports
        should be exportable") and §27 (export format: JSON). Paginates
        internally and caps at max_rows to bound memory/response size for a
        single export request — callers who need more should narrow the
        filters (date range) rather than raising the cap."""
        page = 0
        collected: list[AuditLog] = []
        while len(collected) < max_rows:
            items, total = await self._audit_logs.list_by_workspace(
                workspace_id, entity_type=entity_type, event_type=event_type, status=status,
                user_id=user_id, correlation_id=correlation_id, date_from=date_from, date_to=date_to,
                page=page, size=_EXPORT_PAGE_SIZE,
            )
            if not items:
                break
            collected.extend(items)
            if len(items) < _EXPORT_PAGE_SIZE or len(collected) >= total:
                break
            page += 1
        return collected[:max_rows]
