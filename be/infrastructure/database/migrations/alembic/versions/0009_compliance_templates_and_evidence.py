"""V9: compliance_templates, compliance_template_articles,
compliance_template_rules, compliance_evidence."""

from pathlib import Path

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

_SQL = Path(__file__).resolve().parents[2] / "postgres" / "V9__compliance_templates_and_evidence.sql"


def upgrade() -> None:
    op.execute(_SQL.read_text(encoding="utf-8"))


def downgrade() -> None:
    raise NotImplementedError(
        "No automatic rollback: restore from backup or roll forward "
        "(docs/05-database/05-migrations.md)"
    )
