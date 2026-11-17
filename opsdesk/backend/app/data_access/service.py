import csv
import io
from datetime import datetime, timedelta
from typing import Any, Dict, Generator, List, Optional
from sqlalchemy.orm import Session

from opsdesk.backend.app.core.models import (
    Agency,
    ArchiveTicket,
    SideConversation,
    Ticket,
    TicketLink,
    TicketTheme,
    TimelineEvent,
    User,
)
from opsdesk.backend.app.sla.service import get_current_time


def _apply_export_filters(query, filters: Dict[str, Any], current_user: User):
    """Applies security and user filters to ticket export query."""
    if current_user.role == "requester":
        if current_user.agency_id:
            query = query.filter(Ticket.agency_id == current_user.agency_id)
        else:
            query = query.filter(Ticket.requester_id == current_user.id)
    elif filters.get("agency_id"):
        query = query.filter(Ticket.agency_id == filters["agency_id"])

    if filters.get("status"):
        query = query.filter(Ticket.status == filters["status"])
    if filters.get("priority"):
        query = query.filter(Ticket.priority == filters["priority"])
    if filters.get("region"):
        query = query.filter(Ticket.region == filters["region"])
    if filters.get("intent"):
        query = query.filter(Ticket.intent == filters["intent"])
    if filters.get("tboh"):
        query = query.filter(Ticket.tboh == filters["tboh"])
    if filters.get("date_from"):
        query = query.filter(Ticket.created_at >= filters["date_from"])
    if filters.get("date_to"):
        query = query.filter(Ticket.created_at <= filters["date_to"])

    if filters.get("theme_id"):
        query = query.join(TicketTheme, TicketTheme.ticket_id == Ticket.id).filter(
            TicketTheme.theme_id == filters["theme_id"]
        )

    return query


def get_export_count(
    db: Session,
    filters: Optional[Dict[str, Any]] = None,
    current_user: Optional[User] = None,
) -> int:
    """Returns the exact count matching the export filters."""
    filters = filters or {}
    query = db.query(Ticket)
    if current_user:
        query = _apply_export_filters(query, filters, current_user)
    return query.count()


def stream_tickets_csv(
    db: Session,
    filters: Optional[Dict[str, Any]] = None,
    current_user: Optional[User] = None,
    chunk_size: int = 1000,
) -> Generator[str, None, None]:
    """
    Streams CSV rows in chunks using keyset paging on Ticket.id (OT17).
    Guarantees O(1) memory usage regardless of dataset size (supports 50,000+ rows).
    """
    filters = filters or {}
    output = io.StringIO()
    writer = csv.writer(output)

    # 1. Write Header Row
    headers = [
        "ref",
        "tboh",
        "agency_id",
        "title",
        "priority",
        "intent",
        "intent_source",
        "region",
        "status",
        "owner_id",
        "queue",
        "check_in_at",
        "lcd_at",
        "due_at",
        "created_at",
        "updated_at",
        "closed_at",
    ]
    writer.writerow(headers)
    yield output.getvalue()
    output.seek(0)
    output.truncate(0)

    # 2. Keyset pagination loop on Ticket.id
    last_id = ""
    while True:
        base_query = db.query(Ticket)
        base_query = _apply_export_filters(base_query, filters, current_user)
        if last_id:
            base_query = base_query.filter(Ticket.id > last_id)

        rows = (
            base_query.order_by(Ticket.id.asc())
            .limit(chunk_size)
            .all()
        )

        if not rows:
            break

        for t in rows:
            writer.writerow([
                t.ref,
                t.tboh,
                t.agency_id,
                t.title,
                t.priority,
                t.intent,
                t.intent_source,
                t.region,
                t.status,
                t.owner_id or "",
                t.queue,
                t.check_in_at.isoformat() if t.check_in_at else "",
                t.lcd_at.isoformat() if t.lcd_at else "",
                t.due_at.isoformat() if t.due_at else "",
                t.created_at.isoformat() if t.created_at else "",
                t.updated_at.isoformat() if t.updated_at else "",
                t.closed_at.isoformat() if t.closed_at else "",
            ])

        last_id = rows[-1].id
        yield output.getvalue()
        output.seek(0)
        output.truncate(0)


def archive_closed_tickets(
    db: Session,
    retention_days: int = 90,
    actor_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Retention stance (Section 4.9, OT17):
    Tickets closed longer than retention_days move to archive_tickets.
    They remain searchable by TBOH; nothing is permanently deleted in the demo.
    """
    now = get_current_time()
    cutoff = now - timedelta(days=retention_days)

    # Query closed tickets older than cutoff not already archived
    closed_tickets = (
        db.query(Ticket)
        .filter(
            Ticket.status.in_(["closed", "resolved"]),
            (Ticket.closed_at != None) & (Ticket.closed_at < cutoff)
            | (Ticket.closed_at == None) & (Ticket.updated_at < cutoff),
        )
        .all()
    )

    already_archived_ids = set(
        id_[0] for id_ in db.query(ArchiveTicket.ticket_id).all()
    )

    archived_records = []
    for ticket in closed_tickets:
        if ticket.id in already_archived_ids:
            continue

        # Extract timeline and side conversations into payload
        timeline_rows = (
            db.query(TimelineEvent)
            .filter(TimelineEvent.ticket_id == ticket.id)
            .order_by(TimelineEvent.created_at.asc())
            .all()
        )
        side_rows = (
            db.query(SideConversation)
            .filter(SideConversation.ticket_id == ticket.id)
            .all()
        )

        payload = {
            "ticket": {
                "id": ticket.id,
                "ref": ticket.ref,
                "tboh": ticket.tboh,
                "agency_id": ticket.agency_id,
                "requester_id": ticket.requester_id,
                "title": ticket.title,
                "description": ticket.description,
                "priority": ticket.priority,
                "intent": ticket.intent,
                "region": ticket.region,
                "status": ticket.status,
                "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
                "closed_at": ticket.closed_at.isoformat() if ticket.closed_at else None,
            },
            "timeline": [
                {
                    "type": ev.type,
                    "summary": ev.summary,
                    "created_at": ev.created_at.isoformat() if ev.created_at else None,
                }
                for ev in timeline_rows
            ],
            "side_conversations": [
                {
                    "id": sc.id,
                    "kind": sc.kind,
                    "subject": sc.subject,
                    "status": sc.status,
                }
                for sc in side_rows
            ],
        }

        archive_entry = ArchiveTicket(
            ticket_id=ticket.id,
            ref=ticket.ref,
            tboh=ticket.tboh,
            payload=payload,
            archived_at=now,
        )
        db.add(archive_entry)
        archived_records.append(archive_entry)

    db.commit()

    return {
        "archived_count": len(archived_records),
        "cutoff_date": cutoff.isoformat(),
        "retention_days": retention_days,
    }


def search_archived_tickets(
    db: Session,
    tboh: Optional[str] = None,
    ref: Optional[str] = None,
    current_user: Optional[User] = None,
) -> List[Dict[str, Any]]:
    """Searches archived tickets by TBOH or Ref (OT17)."""
    query = db.query(ArchiveTicket)
    if tboh:
        query = query.filter(ArchiveTicket.tboh == tboh.strip())
    if ref:
        query = query.filter(ArchiveTicket.ref == ref.strip())

    results = []
    for at in query.order_by(ArchiveTicket.archived_at.desc()).limit(100).all():
        ticket_data = at.payload.get("ticket", {})
        # Requester isolation check
        if current_user and current_user.role == "requester":
            if current_user.agency_id and ticket_data.get("agency_id") != current_user.agency_id:
                continue
        results.append({
            "archive_id": at.id,
            "ticket_id": at.ticket_id,
            "ref": at.ref,
            "tboh": at.tboh,
            "archived_at": at.archived_at.isoformat(),
            "payload": at.payload,
        })

    return results
