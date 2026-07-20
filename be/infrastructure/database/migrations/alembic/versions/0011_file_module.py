"""V11: files, file_versions, file_permissions + File permission catalog."""

from pathlib import Path

from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

_SQL = Path(__file__).resolve().parents[2] / "postgres" / "V11__file_module.sql"


def upgrade() -> None:
    op.execute(_SQL.read_text(encoding="utf-8"))


def downgrade() -> None:
    raise NotImplementedError(
        "No automatic rollback: restore from backup or roll forward "
        "(docs/05-database/05-migrations.md)"
    )
