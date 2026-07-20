"""V15: dashboard_widgets table + Dashboard permission catalog
(dashboard.read, dashboard.manage)."""

from pathlib import Path

from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

_SQL = Path(__file__).resolve().parents[2] / "postgres" / "V15__dashboard_widgets.sql"


def upgrade() -> None:
    op.execute(_SQL.read_text(encoding="utf-8"))


def downgrade() -> None:
    raise NotImplementedError(
        "No automatic rollback: restore from backup or roll forward "
        "(docs/05-database/05-migrations.md)"
    )
