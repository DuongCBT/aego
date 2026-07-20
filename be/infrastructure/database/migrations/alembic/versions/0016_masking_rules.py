"""V16: masking_rules table + rule_engine.masking.manage permission."""

from pathlib import Path

from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None

_SQL = Path(__file__).resolve().parents[2] / "postgres" / "V16__masking_rules.sql"


def upgrade() -> None:
    op.execute(_SQL.read_text(encoding="utf-8"))


def downgrade() -> None:
    raise NotImplementedError(
        "No automatic rollback: restore from backup or roll forward "
        "(docs/05-database/05-migrations.md)"
    )
