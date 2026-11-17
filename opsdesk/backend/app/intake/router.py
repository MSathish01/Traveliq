from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user, require_roles
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError, NotFoundError
from opsdesk.backend.app.core.models import AuditEvent, Ticket, TimelineEvent, User
from opsdesk.backend.app.intake.case_memory import generate_story_so_far, search_case_memory
from opsdesk.backend.app.routing.service import route_ticket
from opsdesk.backend.app.sla.service import update_ticket_sla

router = APIRouter(prefix="/intake", tags=["Smart Intake Gate & Case Memory"])


class IntakeOverrideRequest(BaseModel):
    new_color: str = Field(..., pattern=r"^(green|yellow|red)$")
    reason: str = Field(..., min_length=5, description="Mandatory operational justification for intake score override")


class IntakeSpamRequest(BaseModel):
    reason: Optional[str] = "Confirmed spam / malicious ingestion"


@router.get("/items")
def list_intake_items(
    color: Optional[str] = Query(None, pattern=r"^(green|yellow|red)$"),
    intake_status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("agent", "lead", "admin", "escalation_manager")),
):
    """
    Phase 8C: Intake Review page items.
    Lists flagged (Yellow) and held (Red) items with score breakdown and reason codes.
    """
    query = db.query(Ticket).filter(Ticket.status != "closed")

    if color:
        query = query.filter(Ticket.intake_color == color)
    else:
        # Default to reviewing flagged or held items
        query = query.filter(Ticket.intake_color.in_(["yellow", "red"]))

    if intake_status:
        query = query.filter(Ticket.intake_status == intake_status)

    items = query.order_by(Ticket.intake_score.desc(), Ticket.created_at.desc()).limit(limit).all()

    return [
        {
            "id": t.id,
            "ref": t.ref,
            "agency_id": t.agency_id,
            "requester_id": t.requester_id,
            "tboh": t.tboh,
            "title": t.title,
            "description": t.description,
            "priority": t.priority,
            "intent": t.intent,
            "region": t.region,
            "status": t.status,
            "queue": t.queue,
            "source": t.source,
            "intake_status": t.intake_status,
            "intake_score": t.intake_score,
            "intake_color": t.intake_color,
            "intake_reasons": t.intake_reasons or [],
            "urgency_score": t.urgency_score,
            "created_at": t.created_at.isoformat(),
        }
        for t in items
    ]


@router.post("/items/{ticket_id}/release")
def release_intake_item(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin", "escalation_manager")),
):
    """
    Releases a held ticket into standard operational triage queue.
    Append-only audit trail and timeline logged.
    """
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")

    prev_status = ticket.intake_status
    prev_color = ticket.intake_color

    ticket.intake_status = "cleared"
    ticket.intake_color = "green"
    ticket.queue = "triage"

    # Log timeline event
    db.add(
        TimelineEvent(
            ticket_id=ticket.id,
            actor_id=user.id,
            type="intake.released",
            summary=f"Held ticket released from Smart Intake Gate into triage by {user.name}.",
            metadata_json={"previous_status": prev_status, "previous_color": prev_color},
        )
    )

    # Log immutable audit event
    db.add(
        AuditEvent(
            actor_id=user.id,
            action="intake.ticket_released",
            object_type="ticket",
            object_id=ticket.id,
            metadata_json={"ref": ticket.ref, "actor": user.email, "previous_color": prev_color},
        )
    )
    db.commit()

    # Route ticket now that it is cleared
    if not ticket.owner_id:
        route_ticket(db, ticket, actor_id=user.id)
    update_ticket_sla(db, ticket)

    return {
        "status": "success",
        "message": f"Ticket {ticket.ref} released successfully to {ticket.queue} queue.",
        "ticket_id": ticket.id,
        "queue": ticket.queue,
    }


@router.post("/items/{ticket_id}/override")
def override_intake_item(
    ticket_id: str,
    payload: IntakeOverrideRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin")),
):
    """
    Overrides the intake scoring decision. Mandatory operational justification required.
    """
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")

    old_color = ticket.intake_color
    ticket.intake_color = payload.new_color

    if payload.new_color == "green":
        ticket.intake_status = "cleared"
        ticket.queue = "triage"
    elif payload.new_color == "yellow":
        ticket.intake_status = "flagged"
    elif payload.new_color == "red":
        ticket.intake_status = "held"

    reasons = list(ticket.intake_reasons or [])
    reasons.append(f"OVERRIDE_BY_{user.role.upper()}: {payload.reason} (changed from {old_color} to {payload.new_color})")
    ticket.intake_reasons = reasons

    db.add(
        TimelineEvent(
            ticket_id=ticket.id,
            actor_id=user.id,
            type="intake.override",
            summary=f"Intake classification overridden to '{payload.new_color}' by {user.name}. Reason: {payload.reason}",
            metadata_json={"old_color": old_color, "new_color": payload.new_color, "reason": payload.reason},
        )
    )

    db.add(
        AuditEvent(
            actor_id=user.id,
            action="intake.score_override",
            object_type="ticket",
            object_id=ticket.id,
            metadata_json={"ref": ticket.ref, "reason": payload.reason, "new_color": payload.new_color},
        )
    )
    db.commit()

    return {
        "status": "success",
        "message": f"Intake classification overridden to {payload.new_color}.",
        "ticket_id": ticket.id,
        "intake_color": ticket.intake_color,
        "intake_status": ticket.intake_status,
    }


@router.post("/items/{ticket_id}/spam")
def mark_intake_spam(
    ticket_id: str,
    payload: IntakeSpamRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin", "escalation_manager")),
):
    """
    Marks an intake ticket as confirmed spam.
    Ticket is preserved in the database (never deleted) for audit and spam model training.
    """
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")

    ticket.intake_status = "spam"
    ticket.intake_color = "red"
    ticket.status = "closed"

    db.add(
        TimelineEvent(
            ticket_id=ticket.id,
            actor_id=user.id,
            type="intake.marked_spam",
            summary=f"Ticket marked as spam by {user.name}. Reason: {payload.reason}",
            metadata_json={"reason": payload.reason},
        )
    )

    db.add(
        AuditEvent(
            actor_id=user.id,
            action="intake.marked_spam",
            object_type="ticket",
            object_id=ticket.id,
            metadata_json={"ref": ticket.ref, "actor": user.email, "reason": payload.reason},
        )
    )
    db.commit()

    return {
        "status": "success",
        "message": f"Ticket {ticket.ref} marked as spam and isolated.",
        "ticket_id": ticket.id,
    }


@router.get("/tickets/{ticket_id}/case-memory")
def get_ticket_case_memory(
    ticket_id: str,
    query: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Phase 8E: Case Memory (OT28).
    Searches historical tickets inside the same agency to find reworded repeats.
    """
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")

    if user.role == "requester":
        if user.agency_id and ticket.agency_id != user.agency_id:
            raise ForbiddenError("Access forbidden to tickets of other agencies.")

    matches = search_case_memory(db, ticket, query=query)
    return {
        "ticket_id": ticket.id,
        "agency_id": ticket.agency_id,
        "matches_count": len(matches),
        "matches": matches,
    }


@router.get("/tickets/{ticket_id}/story")
def get_ticket_story_so_far(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Phase 8E: Factual 'Story So Far' panel constructed strictly from database facts.
    """
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")

    if user.role == "requester":
        if user.agency_id and ticket.agency_id != user.agency_id:
            raise ForbiddenError("Access forbidden to tickets of other agencies.")

    story = generate_story_so_far(db, ticket)
    return story
