from datetime import datetime, timedelta, timezone
from typing import List, Tuple
from sqlalchemy.orm import Session

from opsdesk.backend.app.core.models import AuditEvent, Ticket, TicketLink, TimelineEvent, utcnow


def evaluate_and_create_links(db: Session, new_ticket: Ticket) -> List[TicketLink]:
    """Evaluates rules L1 and L2 on a ticket and creates auto-links."""
    created_links: List[TicketLink] = []

    # Get existing linked ticket IDs to avoid duplicate links
    existing_linked_ids = set(
        [l.linked_ticket_id for l in db.query(TicketLink).filter(TicketLink.ticket_id == new_ticket.id).all()]
        + [l.ticket_id for l in db.query(TicketLink).filter(TicketLink.linked_ticket_id == new_ticket.id).all()]
    )

    # 1. Rule L1: Same TBOH (Strong, auto-linked)
    same_tboh_tickets = (
        db.query(Ticket)
        .filter(
            Ticket.id != new_ticket.id,
            Ticket.tboh == new_ticket.tboh,
        )
        .all()
    )

    for prior_ticket in same_tboh_tickets:
        if prior_ticket.id not in existing_linked_ids:
            link_a = TicketLink(
                ticket_id=new_ticket.id,
                linked_ticket_id=prior_ticket.id,
                rule="L1",
                strength="strong",
                created_by=new_ticket.requester_id,
            )
            link_b = TicketLink(
                ticket_id=prior_ticket.id,
                linked_ticket_id=new_ticket.id,
                rule="L1",
                strength="strong",
                created_by=new_ticket.requester_id,
            )
            db.add_all([link_a, link_b])
            existing_linked_ids.add(prior_ticket.id)
            created_links.append(link_a)

            # Timeline and Audit Events
            db.add(
                TimelineEvent(
                    ticket_id=new_ticket.id,
                    type="ticket.auto_linked",
                    summary=f"Auto-linked to ticket {prior_ticket.ref} via Rule L1 (Same TBOH: {new_ticket.tboh})",
                    metadata_json={"rule": "L1", "linked_ref": prior_ticket.ref, "strength": "strong"},
                )
            )
            db.add(
                TimelineEvent(
                    ticket_id=prior_ticket.id,
                    type="ticket.auto_linked",
                    summary=f"Auto-linked to new ticket {new_ticket.ref} via Rule L1 (Same TBOH: {new_ticket.tboh})",
                    metadata_json={"rule": "L1", "linked_ref": new_ticket.ref, "strength": "strong"},
                )
            )

    # 2. Rule L2: Same agency and same intent within 30 days (Medium, auto-linked)
    thirty_days_ago = (new_ticket.created_at or utcnow()) - timedelta(days=30)
    same_agency_intent_tickets = (
        db.query(Ticket)
        .filter(
            Ticket.id != new_ticket.id,
            Ticket.agency_id == new_ticket.agency_id,
            Ticket.intent == new_ticket.intent,
            Ticket.created_at >= thirty_days_ago,
        )
        .all()
    )

    for prior_ticket in same_agency_intent_tickets:
        if prior_ticket.id not in existing_linked_ids:
            link_a = TicketLink(
                ticket_id=new_ticket.id,
                linked_ticket_id=prior_ticket.id,
                rule="L2",
                strength="medium",
                created_by=new_ticket.requester_id,
            )
            link_b = TicketLink(
                ticket_id=prior_ticket.id,
                linked_ticket_id=new_ticket.id,
                rule="L2",
                strength="medium",
                created_by=new_ticket.requester_id,
            )
            db.add_all([link_a, link_b])
            existing_linked_ids.add(prior_ticket.id)
            created_links.append(link_a)

            # Timeline Events
            db.add(
                TimelineEvent(
                    ticket_id=new_ticket.id,
                    type="ticket.auto_linked",
                    summary=f"Auto-linked to ticket {prior_ticket.ref} via Rule L2 (Same agency & intent '{new_ticket.intent}' within 30 days)",
                    metadata_json={"rule": "L2", "linked_ref": prior_ticket.ref, "strength": "medium"},
                )
            )
            db.add(
                TimelineEvent(
                    ticket_id=prior_ticket.id,
                    type="ticket.auto_linked",
                    summary=f"Auto-linked to new ticket {new_ticket.ref} via Rule L2 (Same agency & intent '{new_ticket.intent}' within 30 days)",
                    metadata_json={"rule": "L2", "linked_ref": new_ticket.ref, "strength": "medium"},
                )
            )

    if created_links:
        db.commit()

    return created_links


def get_suggested_links(db: Session, ticket: Ticket) -> List[dict]:
    """Evaluates rule L3: Same agency, different intent, within 7 days (Weak, suggested only)."""
    seven_days_ago = (ticket.created_at or utcnow()) - timedelta(days=7)
    seven_days_ahead = (ticket.created_at or utcnow()) + timedelta(days=7)

    # Exclude already linked tickets
    linked_ids = set(
        [l.linked_ticket_id for l in db.query(TicketLink).filter(TicketLink.ticket_id == ticket.id).all()]
        + [l.ticket_id for l in db.query(TicketLink).filter(TicketLink.linked_ticket_id == ticket.id).all()]
        + [ticket.id]
    )

    candidates = (
        db.query(Ticket)
        .filter(
            Ticket.id.notin_(linked_ids),
            Ticket.agency_id == ticket.agency_id,
            Ticket.intent != ticket.intent,
            Ticket.created_at >= seven_days_ago,
            Ticket.created_at <= seven_days_ahead,
        )
        .order_by(Ticket.created_at.desc())
        .limit(10)
        .all()
    )

    suggestions = []
    for cand in candidates:
        suggestions.append({
            "ticket_id": cand.id,
            "ref": cand.ref,
            "title": cand.title,
            "tboh": cand.tboh,
            "intent": cand.intent,
            "status": cand.status,
            "priority": cand.priority,
            "rule": "L3",
            "strength": "weak",
            "reason": f"Same agency within 7 days with intent '{cand.intent}'",
            "created_at": cand.created_at,
        })
    return suggestions
