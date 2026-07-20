from typing import Any

from sqlalchemy import Index, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database.postgres.base import Base
from infrastructure.database.postgres.models.mixins import (
    AuditColumnsMixin,
    OptimisticLockMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class WorkspaceModel(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    AuditColumnsMixin,
    SoftDeleteMixin,
    OptimisticLockMixin,
    Base,
):
    __tablename__ = "workspaces"
    __table_args__ = (
        # Partial unique: soft-deleted workspaces release their name (V1 migration).
        Index(
            "uq_workspaces_name",
            "name",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
