from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from opsdesk.backend.app.core.config import settings
from opsdesk.backend.app.core.logging import logger

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=settings.DEBUG,
)

if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

    def ensure_sqlite_schema():
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())

        if "tickets" in tables:
            existing = {column["name"] for column in inspector.get_columns("tickets")}
            for column_name, ddl in {
                "intent_source": "VARCHAR(20) DEFAULT 'manual'",
                "region": "VARCHAR(80) DEFAULT 'unknown'",
                "due_at": "DATETIME",
                "urgency_score": "INTEGER DEFAULT 0",
                "urgency_breakdown": "JSON DEFAULT '{}'",
                "save_window_active": "BOOLEAN DEFAULT 0",
                "save_window_breach_minutes": "INTEGER",
                "source": "VARCHAR(20) DEFAULT 'web_form'",
                "intake_status": "VARCHAR(20) DEFAULT 'cleared'",
                "intake_score": "INTEGER DEFAULT 0",
                "intake_color": "VARCHAR(10) DEFAULT 'green'",
                "intake_reasons": "JSON DEFAULT '[]'",
                "ack_sent": "BOOLEAN DEFAULT 0",
                "ack_skipped_reason": "VARCHAR(100)",
                # T9: Archival fields
                "archived": "BOOLEAN DEFAULT 0 NOT NULL",
                "archived_at": "DATETIME",
            }.items():
                if column_name not in existing:
                    with engine.begin() as connection:
                        connection.execute(text(f"ALTER TABLE tickets ADD COLUMN {column_name} {ddl}"))

        if "ticket_links" in tables:
            existing = {column["name"] for column in inspector.get_columns("ticket_links")}
            if "similarity" not in existing:
                with engine.begin() as connection:
                    connection.execute(text("ALTER TABLE ticket_links ADD COLUMN similarity FLOAT"))

        if "outbox" in tables:
            existing = {column["name"] for column in inspector.get_columns("outbox")}
            if "message_id" not in existing:
                with engine.begin() as connection:
                    connection.execute(text("ALTER TABLE outbox ADD COLUMN message_id VARCHAR(36)"))

        if "themes" in tables:
            existing = {column["name"] for column in inspector.get_columns("themes")}
            if "product_or_bug_link" not in existing:
                with engine.begin() as connection:
                    connection.execute(text("ALTER TABLE themes ADD COLUMN product_or_bug_link VARCHAR(255)"))

        if "archive_tickets" in tables:
            existing = {column["name"] for column in inspector.get_columns("archive_tickets")}
            for col, ddl in {"tboh": "VARCHAR(32) DEFAULT 'UNKNOWN'", "ref": "VARCHAR(24) DEFAULT 'UNKNOWN'"}.items():
                if col not in existing:
                    with engine.begin() as connection:
                        connection.execute(text(f"ALTER TABLE archive_tickets ADD COLUMN {col} {ddl}"))

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

if settings.DATABASE_URL.startswith("sqlite"):
    try:
        ensure_sqlite_schema()
    except Exception as exc:  # pragma: no cover - best-effort startup repair
        logger.warning("SQLite schema compatibility check failed: %s", exc)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
