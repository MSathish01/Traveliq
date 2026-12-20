"""T9: Add archived and archived_at fields to tickets table.

Revision ID: 0002_t9_archival
Revises: 0001_baseline
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = "0002_t9_archival"
down_revision = "0001_baseline"
branch_labels = None
depends_on = None


def _column_exists(table: str, column: str) -> bool:
    bind = op.get_bind()
    insp = inspect(bind)
    return any(c["name"] == column for c in insp.get_columns(table))


def upgrade() -> None:
    # Add archived boolean flag (default False — existing tickets not archived)
    if not _column_exists("tickets", "archived"):
        op.add_column(
            "tickets",
            sa.Column("archived", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        op.create_index("ix_tickets_archived", "tickets", ["archived"])

    # Add archived_at timestamp (nullable — only set when archived)
    if not _column_exists("tickets", "archived_at"):
        op.add_column(
            "tickets",
            sa.Column("archived_at", sa.DateTime(), nullable=True)
        )


def downgrade() -> None:
    # Remove archival columns if rolling back
    bind = op.get_bind()
    insp = inspect(bind)
    cols = {c["name"] for c in insp.get_columns("tickets")}

    if "archived_at" in cols:
        op.drop_column("tickets", "archived_at")

    if "archived" in cols:
        # Drop index first
        try:
            op.drop_index("ix_tickets_archived", table_name="tickets")
        except Exception:
            pass
        op.drop_column("tickets", "archived")
