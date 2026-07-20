import uuid
from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import datetime

from domain.entities.audit_log import AuditLog
from domain.value_objects.audit import AuditEventType, AuditStatus


class AuditLogRepository(ABC):
    @abstractmethod
    async def add(self, entry: AuditLog) -> None:
        """Audit records are append-only — no update/delete method exists for
        ad-hoc mutation by design. `delete_by_ids` below is the one
        sanctioned exception (retention purge, never called directly by
        application code without archiving first)."""

    @abstractmethod
    async def list_by_workspace(
        self,
        workspace_id: uuid.UUID,
        *,
        entity_type: str | None = None,
        event_type: AuditEventType | None = None,
        event_types: Sequence[AuditEventType] | None = None,
        status: AuditStatus | None = None,
        user_id: uuid.UUID | None = None,
        correlation_id: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 0,
        size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        """Filters per docs/07-security/03-audit-log.md §25 (Search and
        Reporting: User, Workspace, Resource, Event Type, Date Range,
        Status, Correlation ID). `entity_type` doubles as the doc's
        "Resource" filter. `event_types` is a multi-value alternative to the
        singular `event_type` — used by the User/Policy Activity presets,
        which each span more than one category (e.g. User Activity =
        AUTHENTICATION + AUTHORIZATION). If both are given, `event_type`
        wins."""

    @abstractmethod
    async def find_expired(
        self, event_type: AuditEventType, *, older_than: datetime, limit: int
    ) -> list[AuditLog]:
        """System-wide (NOT workspace-scoped) — retention purge is an
        operational/compliance sweep across every tenant, not a single
        workspace's view (docs §22 Retention Policy). Returns up to `limit`
        entries of `event_type` with created_at < older_than, oldest first."""

    @abstractmethod
    async def delete_by_ids(self, ids: Sequence[uuid.UUID]) -> int:
        """The one sanctioned exception to "append-only, no update/delete"
        (docs §23 Immutability). Permitted ONLY after the caller has already
        archived the entries elsewhere — see
        application/services/audit_retention_service.py, which reconciles
        §22 (finite retention) with §23 (never deleted) via archive-then-
        purge. Returns the number of rows actually deleted."""
