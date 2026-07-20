import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column


class UUIDPrimaryKeyMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class AuditColumnsMixin:
    """created_by/updated_by standard columns (CLAUDE.md database rules).
    use_alter breaks the workspaces <-> users FK cycle (workspaces.created_by
    -> users.id while users.workspace_id -> workspaces.id)."""

    created_by: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", use_alter=True), nullable=True
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", use_alter=True), nullable=True
    )


class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_by: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", use_alter=True), nullable=True
    )


class OptimisticLockMixin:
    """Plain counter column matching the migrations. Application services are
    responsible for compare-and-set semantics; SQLAlchemy mapper-level
    version_id_col wiring is deliberately not enabled yet."""

    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
