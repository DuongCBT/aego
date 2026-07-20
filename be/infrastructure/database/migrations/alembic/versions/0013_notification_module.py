"""V13: notification_templates, notification_channel_configs, notifications
+ Notification permission catalog."""

from pathlib import Path

from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

_SQL = Path(__file__).resolve().parents[2] / "postgres" / "V13__notification_module.sql"


def upgrade() -> None:
    op.execute(_SQL.read_text(encoding="utf-8"))


def downgrade() -> None:
    raise NotImplementedError(
        "No automatic rollback: restore from backup or roll forward "
        "(docs/05-database/05-migrations.md)"
    )
