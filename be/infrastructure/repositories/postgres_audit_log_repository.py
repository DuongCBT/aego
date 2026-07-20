import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.audit_log import AuditLog
from domain.repositories.audit_log_repository import AuditLogRepository
from domain.value_objects.audit import AuditEventType, AuditStatus
from infrastructure.database.postgres.models.audit_log import AuditLogModel
from infrastructure.observability.request_context import get_request_context


class PostgresAuditLogRepository(AuditLogRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, entry: AuditLog) -> None:
        # Best-effort enrichment from the current request context (docs
        # §13-§15) for whichever fields the caller didn't already set
        # explicitly - most application services have no HTTP request to
        # pull these from directly (Clean Architecture keeps them
        # framework-agnostic).
        context = get_request_context()
        self._session.add(
            AuditLogModel(
                id=entry.id,
                user_id=entry.user_id,
                entity_type=entry.entity_type,
                entity_id=entry.entity_id,
                action=entry.action,
                detail=entry.detail,
                workspace_id=entry.workspace_id or _parse_uuid(context.workspace_id),
                session_id=entry.session_id or context.session_id,
                event_type=entry.event_type.value,
                status=entry.status.value,
                ip_address=entry.ip_address or context.ip_address,
                user_agent=entry.user_agent or context.user_agent,
                correlation_id=entry.correlation_id or context.correlation_id,
            )
        )
        await self._session.flush()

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
        # Filtering directly on the workspace_id column (V12) rather than
        # joining through users: a JOIN would silently exclude
        # system-generated rows with user_id NULL, which is exactly the
        # kind of entry an auditor most needs to find.
        conditions = [AuditLogModel.workspace_id == workspace_id]
        if entity_type is not None:
            conditions.append(AuditLogModel.entity_type == entity_type)
        if event_type is not None:
            conditions.append(AuditLogModel.event_type == event_type.value)
        elif event_types:
            conditions.append(AuditLogModel.event_type.in_([et.value for et in event_types]))
        if status is not None:
            conditions.append(AuditLogModel.status == status.value)
        if user_id is not None:
            conditions.append(AuditLogModel.user_id == user_id)
        if correlation_id is not None:
            conditions.append(AuditLogModel.correlation_id == correlation_id)
        if date_from is not None:
            conditions.append(AuditLogModel.created_at >= date_from)
        if date_to is not None:
            conditions.append(AuditLogModel.created_at <= date_to)

        count_stmt = select(func.count()).select_from(AuditLogModel).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(AuditLogModel)
            .where(*conditions)
            .order_by(AuditLogModel.created_at.desc())
            .offset(page * size)
            .limit(size)
        )
        result = await self._session.execute(stmt)
        items = [_to_entity(model) for model in result.scalars().all()]
        return items, total

    async def find_expired(
        self, event_type: AuditEventType, *, older_than: datetime, limit: int
    ) -> list[AuditLog]:
        stmt = (
            select(AuditLogModel)
            .where(AuditLogModel.event_type == event_type.value, AuditLogModel.created_at < older_than)
            .order_by(AuditLogModel.created_at.asc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return [_to_entity(model) for model in result.scalars().all()]

    async def delete_by_ids(self, ids: Sequence[uuid.UUID]) -> int:
        if not ids:
            return 0
        result = await self._session.execute(delete(AuditLogModel).where(AuditLogModel.id.in_(ids)))
        await self._session.flush()
        return result.rowcount or 0


def _parse_uuid(value: str | None) -> uuid.UUID | None:
    if not value:
        return None
    try:
        return uuid.UUID(value)
    except ValueError:
        return None


def _to_entity(model: AuditLogModel) -> AuditLog:
    return AuditLog(
        id=model.id,
        user_id=model.user_id,
        entity_type=model.entity_type,
        entity_id=model.entity_id,
        action=model.action,
        created_at=model.created_at,
        detail=model.detail,
        workspace_id=model.workspace_id,
        session_id=model.session_id,
        event_type=AuditEventType(model.event_type),
        status=AuditStatus(model.status),
        ip_address=model.ip_address,
        user_agent=model.user_agent,
        correlation_id=model.correlation_id,
    )
