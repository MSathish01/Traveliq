"""Adopt the existing OpsDesk database schema.

Revision ID: 0001_baseline
Revises:
"""
from alembic import op
from sqlalchemy import inspect

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None

REQUIRED_TABLES = {
    "agencies",
    "archive_tickets",
    "audit_events",
    "config_versions",
    "escalations",
    "outbox",
    "region_calendar",
    "routing_decisions",
    "side_conversations",
    "side_messages",
    "side_recipients",
    "sla_state",
    "themes",
    "ticket_links",
    "ticket_themes",
    "tickets",
    "timeline_events",
    "transfer_reviews",
    "user_sessions",
    "users",
}


def upgrade() -> None:
    existing_tables = set(inspect(op.get_bind()).get_table_names())
    missing_tables = REQUIRED_TABLES - existing_tables
    if missing_tables:
        names = ", ".join(sorted(missing_tables))
        raise RuntimeError(
            "The baseline migration expects an existing OpsDesk schema; "
            f"missing tables: {names}"
        )


def downgrade() -> None:
    raise RuntimeError(
        "The baseline migration adopts an existing schema and cannot be downgraded safely."
    )
