"""Original five-table foundation, retained as a genuine migration baseline."""
from alembic import op
import sqlalchemy as sa

revision = "0001_foundation"
down_revision = None
branch_labels = None
depends_on = None


def columns():
    return [sa.Column("id", sa.String(36), primary_key=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False)]


def upgrade():
    op.create_table("agents", *columns(), sa.Column("name", sa.String(120), nullable=False), sa.Column("owner", sa.String(120), nullable=False), sa.Column("description", sa.Text(), nullable=False), sa.Column("status", sa.String(24), nullable=False))
    op.create_table("investigations", *columns(), sa.Column("objective", sa.Text(), nullable=False), sa.Column("status", sa.String(24), nullable=False))
    op.create_table("evidence_records", *columns(), sa.Column("investigation_id", sa.String(36), sa.ForeignKey("investigations.id"), nullable=False), sa.Column("kind", sa.String(24), nullable=False), sa.Column("summary", sa.Text(), nullable=False))
    op.create_table("reputation_events", *columns(), sa.Column("agent_id", sa.String(36), sa.ForeignKey("agents.id"), nullable=False), sa.Column("criterion", sa.Text(), nullable=False))
    op.create_table("simulation_runs", *columns(), sa.Column("scenario", sa.String(120), nullable=False), sa.Column("status", sa.String(24), nullable=False))


def downgrade():
    for table in ["reputation_events", "evidence_records", "simulation_runs", "investigations", "agents"]:
        op.drop_table(table)
