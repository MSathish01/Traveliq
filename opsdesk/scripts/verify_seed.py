"""Verify that the OpsDesk database seed is complete and covers all required scenarios."""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import func

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    ConfigVersion,
    Escalation,
    OutboxMessage,
    SideConversation,
    SideMessage,
    SideRecipient,
    SlaState,
    Theme,
    Ticket,
    TicketLink,
    TicketTheme,
    TimelineEvent,
    TransferReview,
    User,
)


def verify_seed() -> int:
    db = SessionLocal()
    failures: list[str] = []
    try:
        models = [
            ("agencies", Agency),
            ("users", User),
            ("tickets", Ticket),
            ("ticket_links", TicketLink),
            ("timeline_events", TimelineEvent),
            ("side_conversations", SideConversation),
            ("side_messages", SideMessage),
            ("side_recipients", SideRecipient),
            ("outbox_messages", OutboxMessage),
            ("transfer_reviews", TransferReview),
            ("sla_states", SlaState),
            ("escalations", Escalation),
            ("themes", Theme),
            ("ticket_themes", TicketTheme),
            ("config_versions", ConfigVersion),
            ("audit_events", AuditEvent),
        ]

        print("=== Table Row Counts ===")
        for label, model in models:
            count = db.query(model).count()
            print(f"  {label:<20} {count}")
            if count == 0:
                failures.append(f"Table '{label}' is empty (0 rows)")

        print("\n=== Journey & Scenario Checks ===")
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        # 1. Check-in / LCD distance buckets
        open_tickets = db.query(Ticket).filter(Ticket.status.notin_(["resolved", "closed"])).all()
        buckets = {"<=24h": 0, "24h-72h": 0, "72h-7d": 0, ">7d": 0}
        for t in open_tickets:
            candidates = [dt for dt in (t.check_in_at, t.lcd_at) if dt is not None and dt > now]
            if not candidates:
                continue
            hours = (min(candidates) - now).total_seconds() / 3600.0
            if hours <= 24:
                buckets["<=24h"] += 1
            elif hours <= 72:
                buckets["24h-72h"] += 1
            elif hours <= 168:
                buckets["72h-7d"] += 1
            else:
                buckets[">7d"] += 1

        print(f"  Deadline buckets: {buckets}")
        for bucket_name, cnt in buckets.items():
            if cnt == 0:
                failures.append(f"No open ticket found in deadline bucket '{bucket_name}'")

        # 2. Repeat contacts on one TBOH
        repeat_tboh = (
            db.query(Ticket.tboh, func.count(Ticket.id))
            .group_by(Ticket.tboh)
            .having(func.count(Ticket.id) >= 2)
            .all()
        )
        print(f"  Repeat TBOH groups: {len(repeat_tboh)}")
        if not repeat_tboh:
            failures.append("No repeat contacts sharing a TBOH")

        # 3. Resolved tickets
        resolved_count = db.query(Ticket).filter(Ticket.status == "resolved").count()
        print(f"  Resolved tickets: {resolved_count}")
        if resolved_count == 0:
            failures.append("No resolved tickets found")

        # 4. Transferred tickets with active supplier threads
        transfer_with_thread = (
            db.query(TransferReview)
            .join(SideConversation, SideConversation.ticket_id == TransferReview.ticket_id)
            .count()
        )
        print(f"  Transferred tickets with supplier threads: {transfer_with_thread}")
        if transfer_with_thread == 0:
            failures.append("No transferred tickets with active supplier threads")

        # 5. Escalations
        esc_count = db.query(Escalation).count()
        print(f"  Escalations: {esc_count}")
        if esc_count == 0:
            failures.append("No escalations found")

        # 6. Agents with different loads
        agents = db.query(User).filter(User.role == "agent").all()
        loads = {
            db.query(Ticket)
            .filter(Ticket.owner_id == a.id, Ticket.status.notin_(["resolved", "closed"]))
            .count()
            for a in agents
        }
        print(f"  Distinct agent active loads: {sorted(loads)}")
        if len(loads) < 2:
            failures.append("Agents do not have varied active ticket loads")

        # 7. Old closed tickets for archival (>90 days)
        cutoff = now - timedelta(days=90)
        old_closed = (
            db.query(Ticket)
            .filter(Ticket.status == "closed", Ticket.closed_at < cutoff)
            .count()
        )
        print(f"  Archival-eligible old closed tickets (>90d): {old_closed}")
        if old_closed == 0:
            failures.append("No closed tickets older than 90 days for archival")

        # 8. Spread of themes
        used_themes = db.query(TicketTheme.theme_id).distinct().count()
        print(f"  Distinct themes applied to tickets: {used_themes}")
        if used_themes < 3:
            failures.append(f"Expected >= 3 distinct themes applied, got {used_themes}")

        if failures:
            print("\nSEED VERIFICATION FAILED:")
            for f in failures:
                print(f"  - {f}")
            return 1

        print("\nALL SEED VERIFICATION CHECKS PASSED.")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(verify_seed())
