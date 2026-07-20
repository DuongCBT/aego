import uuid

from sqlalchemy import ForeignKey, Index, String, Text, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from infrastructure.database.postgres.base import Base
from infrastructure.database.postgres.models.mixins import (
    AuditColumnsMixin,
    OptimisticLockMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class DepartmentModel(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    AuditColumnsMixin,
    SoftDeleteMixin,
    OptimisticLockMixin,
    Base,
):
    __tablename__ = "departments"
    __table_args__ = (
        Index(
            "uq_departments_workspace_name",
            "workspace_id",
            "name",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("workspaces.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
