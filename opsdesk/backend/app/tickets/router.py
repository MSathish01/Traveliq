import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.config import settings
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError, NotFoundError, ConflictError
from opsdesk.backend.app.core.models import (
    AuditEvent,
    Ticket,
    TicketLink,
    TimelineEvent,
    User,
    utcnow,
)
from opsdesk.backend.app.tickets.schemas import (
    TicketAssignment,
    TicketCreate,
    TicketLinkCreate,
    TicketRead,
    TicketStatusUpdate,
)

router = APIRouter(prefix="/tickets")

ALLOWED_STATUS_TRANSITIONS = {
    "new": {"open"},
    "open": {"pending", "escalated", "resolved"},
    "pending": {"open", "escalated", "resolved"},
    "escalated": {"open", "pending", "resolved"},
    "resolved": {"closed", "open"},
    "closed": set(),
}


def _ticket_payload(ticket: Ticket) -> dict:
    return TicketRead.model_validate(ticket).model_dump()


def _create_timeline_event(db: Session, ticket_id: str, event_type: str, summary: str, actor_id: str | None = None, metadata: dict | None = None):
    db.add(TimelineEvent(ticket_id=ticket_id, actor_id=actor_id, type=event_type, summary=summary, metadata_json=metadata or {}))


def _generate_ref() -> str:
    return f"OPS-{datetime.utcnow().strftime('%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"


def _ensure_ticket_access(ticket: Ticket, user: User) -> None:
    if user.role == "requester":
        if user.agency_id and ticket.agency_id != user.agency_id:
            raise ForbiddenError("You cannot access tickets belonging to another agency")
        if not user.agency_id and ticket.requester_id != user.id:
            raise ForbiddenError("You can only access your own tickets")


@router.get("", response_model=list[TicketRead])
def list_tickets(
    status: str | None = None,
    queue: str | None = None,
    owner_id: str | None = None,
    agency_id: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(Ticket)
    if user.role == "requester":
        if user.agency_id:
            query = query.filter(Ticket.agency_id == user.agency_id)
        else:
            query = query.filter(Ticket.requester_id == user.id)
    elif user.role in {"agent", "lead", "admin", "escalation_manager"}:
        if agency_id is not None:
            query = query.filter(Ticket.agency_id == agency_id)
        elif user.agency_id:
            query = query.filter(Ticket.agency_id == user.agency_id)
        else:
            query = query.filter((Ticket.owner_id == user.id) | (Ticket.requester_id == user.id) | (Ticket.queue != "triage"))
    if status:
        query = query.filter(Ticket.status == status)
    if queue:
        query = query.filter(Ticket.queue == queue)
    if owner_id:
        query = query.filter(Ticket.owner_id == owner_id)
    if agency_id:
        query = query.filter(Ticket.agency_id == agency_id)
    return query.order_by(Ticket.created_at.desc()).limit(limit).all()


@router.post("", response_model=TicketRead)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not settings.validate_tboh(payload.tboh):
        raise HTTPException(status_code=400, detail="Invalid TBOH format")
    if payload.requester_id is None:
        payload.requester_id = user.id
    if payload.requester_id != user.id and user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents and admins may create tickets for other requesters")

    agency = db.query(User).filter(User.id == payload.agency_id).first()
    if agency is None:
        agency_obj = db.query(User).filter(User.role == "requester", User.agency_id == payload.agency_id).first()
        if agency_obj is None:
            agency_obj = db.query(User).filter(User.id == payload.agency_id).first()
        if agency_obj is not None:
            payload.agency_id = agency_obj.agency_id or payload.agency_id
    if payload.requester_id:
        requester = db.query(User).filter(User.id == payload.requester_id, User.active.is_(True)).first()
        if requester is None:
            raise NotFoundError("Requester not found")
    ticket = Ticket(
        ref=_generate_ref(),
        agency_id=payload.agency_id,
        requester_id=payload.requester_id,
        tboh=payload.tboh,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        intent=payload.intent,
        intent_source="manual",
        region=payload.region,
        status="new",
        owner_id=payload.owner_id,
        queue=payload.queue,
        check_in_at=payload.check_in_at,
        lcd_at=payload.lcd_at,
        due_at=payload.check_in_at if payload.check_in_at else payload.lcd_at,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    _create_timeline_event(db, ticket.id, "ticket.created", f"Ticket {ticket.ref} was created", actor_id=user.id, metadata={"title": ticket.title})
    db.add(AuditEvent(actor_id=user.id, action="ticket.create", object_type="ticket", object_id=ticket.id, metadata_json={"ref": ticket.ref}))
    db.commit()
    return _ticket_payload(ticket)


@router.get("/{ticket_id}", response_model=TicketRead)
def get_ticket(ticket_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    _ensure_ticket_access(ticket, user)
    return _ticket_payload(ticket)


@router.patch("/{ticket_id}/status", response_model=TicketRead)
def update_ticket_status(ticket_id: str, payload: TicketStatusUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    _ensure_ticket_access(ticket, user)
    current = ticket.status
    if payload.status not in ALLOWED_STATUS_TRANSITIONS.get(current, set()):
        raise ConflictError(f"Status cannot move from {current} to {payload.status}")
    ticket.status = payload.status
    if payload.status == "closed":
        ticket.closed_at = utcnow()
    elif current == "closed" and payload.status == "open":
        ticket.closed_at = None
    ticket.updated_at = utcnow()
    _create_timeline_event(db, ticket.id, "ticket.status_changed", f"Status changed from {current} to {payload.status}", actor_id=user.id, metadata={"from": current, "to": payload.status})
    db.add(AuditEvent(actor_id=user.id, action="ticket.status_changed", object_type="ticket", object_id=ticket.id, metadata_json={"from": current, "to": payload.status}))
    db.commit()
    db.refresh(ticket)
    return _ticket_payload(ticket)


@router.patch("/{ticket_id}/assign", response_model=TicketRead)
def assign_ticket(ticket_id: str, payload: TicketAssignment, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents and managers may assign tickets")
    ticket.owner_id = payload.owner_id
    if payload.queue:
        ticket.queue = payload.queue
    ticket.updated_at = utcnow()
    _create_timeline_event(db, ticket.id, "ticket.assigned", f"Ticket assigned to owner {payload.owner_id or 'unassigned'}", actor_id=user.id, metadata={"owner_id": payload.owner_id, "queue": ticket.queue})
    db.commit()
    db.refresh(ticket)
    return _ticket_payload(ticket)


@router.post("/{ticket_id}/links", response_model=dict)
def create_ticket_link(ticket_id: str, payload: TicketLinkCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    linked = db.query(Ticket).filter(Ticket.id == payload.linked_ticket_id).first()
    if linked is None:
        raise NotFoundError("Linked ticket not found")
    if payload.created_by is None:
        payload.created_by = user.id
    link = TicketLink(
        ticket_id=ticket_id,
        linked_ticket_id=payload.linked_ticket_id,
        rule=payload.rule,
        strength=payload.strength,
        similarity=payload.similarity,
        created_by=payload.created_by,
    )
    db.add(link)
    _create_timeline_event(db, ticket_id, "ticket.linked", f"Ticket linked to {linked.ref}", actor_id=user.id, metadata={"linked_ticket_id": linked.id, "rule": payload.rule})
    db.commit()
    return {"status": "linked", "link_id": link.id}


@router.get("/{ticket_id}/links", response_model=list[dict])
def list_ticket_links(ticket_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    _ensure_ticket_access(ticket, user)
    rows = db.query(TicketLink).filter(TicketLink.ticket_id == ticket_id).all()
    return [{"id": r.id, "linked_ticket_id": r.linked_ticket_id, "rule": r.rule, "strength": r.strength, "created_at": r.created_at.isoformat()} for r in rows]


@router.get("/ref/{ref}", response_model=TicketRead)
def get_ticket_by_ref(ref: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.ref == ref).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    _ensure_ticket_access(ticket, user)
    return _ticket_payload(ticket)
