import json
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from domain.entities.audit_log import AuditLog
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.repositories.file_storage import FileStorage
from domain.services.audit_retention_policy import RETENTION_DAYS_BY_EVENT_TYPE, compute_cutoff
from domain.value_objects.audit import AuditEventType

_BATCH_SIZE = 500


class AuditRetentionService:
    """Reconciles docs/07-security/03-audit-log.md §22 (Retention Policy —
    finite per-category limits) with §23 (Immutability — "must never be
    deleted") by archiving expired records to external JSON storage before
    removing them from the live audit_log table: the data is relocated, not
    destroyed. Permanent categories (retention_days=None) are never
    touched."""

    def __init__(self, audit_log_repository: AuditLogRepository, file_storage: FileStorage) -> None:
        self._audit_logs = audit_log_repository
        self._file_storage = file_storage

    def get_policy(self) -> dict[AuditEventType, int | None]:
        return dict(RETENTION_DAYS_BY_EVENT_TYPE)

    async def archive_and_purge_expired(self, actor_id: uuid.UUID) -> dict[str, dict[str, Any]]:
        """Meant to be triggered by an external scheduler (cron / k8s
        CronJob), same pattern as
        NotificationQueueService.process_due_retries() — no in-process
        scheduler exists in this codebase."""
        results: dict[str, dict[str, Any]] = {}
        for event_type, days in RETENTION_DAYS_BY_EVENT_TYPE.items():
            if days is None:
                continue
            archived_count, archive_paths = await self._archive_and_purge_category(event_type)
            results[event_type.value] = {"archived_count": archived_count, "archive_paths": archive_paths}
            if archived_count:
                cutoff = compute_cutoff(event_type)
                await self._audit_logs.add(
                    AuditLog.record(
                        actor_id,
                        "AuditLog",
                        None,
                        "AUDIT_LOG_RETENTION_PURGED",
                        detail={
                            "event_type": event_type.value,
                            "archived_count": archived_count,
                            "cutoff": cutoff.isoformat() if cutoff else None,
                        },
                        event_type=AuditEventType.SYSTEM,
                    )
                )
        return results

    async def _archive_and_purge_category(self, event_type: AuditEventType) -> tuple[int, list[str]]:
        cutoff = compute_cutoff(event_type)
        assert cutoff is not None  # caller already skips Permanent categories
        archived_count = 0
        archive_paths: list[str] = []

        while True:
            batch = await self._audit_logs.find_expired(event_type, older_than=cutoff, limit=_BATCH_SIZE)
            if not batch:
                break

            by_workspace: dict[str, list[AuditLog]] = defaultdict(list)
            for entry in batch:
                key = str(entry.workspace_id) if entry.workspace_id else "system"
                by_workspace[key].append(entry)

            for workspace_key, entries in by_workspace.items():
                payload = json.dumps([_serialize(entry) for entry in entries], default=str).encode("utf-8")
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
                stored = await self._file_storage.save(
                    workspace_id=workspace_key,
                    file_name=f"audit-archive-{event_type.value.lower()}-{stamp}-{uuid.uuid4().hex[:8]}.json",
                    content=payload,
                )
                archive_paths.append(stored.storage_path)

            deleted = await self._audit_logs.delete_by_ids([entry.id for entry in batch])
            archived_count += deleted

            if len(batch) < _BATCH_SIZE:
                break

        return archived_count, archive_paths


def _serialize(entry: AuditLog) -> dict[str, Any]:
    return {
        "id": str(entry.id),
        "user_id": str(entry.user_id) if entry.user_id else None,
        "workspace_id": str(entry.workspace_id) if entry.workspace_id else None,
        "session_id": entry.session_id,
        "entity_type": entry.entity_type,
        "entity_id": str(entry.entity_id) if entry.entity_id else None,
        "action": entry.action,
        "event_type": entry.event_type.value,
        "status": entry.status.value,
        "detail": entry.detail,
        "ip_address": entry.ip_address,
        "user_agent": entry.user_agent,
        "correlation_id": entry.correlation_id,
        "created_at": entry.created_at.isoformat(),
    }
