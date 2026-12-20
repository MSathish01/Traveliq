import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.conversations.schemas import TicketTransferRequest, TicketTransferResponse
from opsdesk.backend.app.conversations.service import transfer_ticket_and_review
from opsdesk.backend.app.core.config import settings
from opsdesk.backend.app.sla.schemas import EscalateRequest, ReturnEscalationRequest
from opsdesk.backend.app.sla.service import (
    escalate_ticket_operation,
    return_ticket_from_escalation,
    update_ticket_sla,
)
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ConflictError, ForbiddenError, NotFoundError
from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    Ticket,
    TicketLink,
    TimelineEvent,
    User,
    utcnow,
)
from opsdesk.backend.app.intent.service import suggest_intent
from opsdesk.backend.app.linking.service import evaluate_and_create_links, get_suggested_links
from opsdesk.backend.app.routing.service import assign_ticket_owner, route_ticket
from opsdesk.backend.app.tickets.schemas import (
    TicketAssignment,
    TicketCreate,
    TicketLinkCreate,
    TicketLinkRead,
    TicketRead,
    TicketStatusUpdate,
    TimelineEventRead,
)

router = APIRouter(prefix="/tickets", tags=["Tickets"])

ALLOWED_STATUS_TRANSITIONS = {
    "new": {"open"},
    "open": {"pending", "escalated", "resolved"},
    "pending": {"open", "escalated", "resolved"},
    "escalated": {"open", "pending", "resolved"},
    "resolved": {"closed", "open"},
    "closed": set(),
}


def _ticket_payload(ticket: Ticket, db: Session | None = None) -> dict:
    data = TicketRead.model_validate(ticket).model_dump()
    if db:
        if ticket.owner_id:
            owner = db.query(User).filter(User.id == ticket.owner_id).first()
            if owner:
                data["owner_name"] = owner.name
        from opsdesk.backend.app.insights.service import get_ticket_themes
        from opsdesk.backend.app.sla.service import get_next_deadline_info
        
        applied_themes = get_ticket_themes(db, ticket.id)
        data["themes"] = [t.name for t in applied_themes]
        
        # T1: Add next deadline information
        next_deadline = get_next_deadline_info(ticket)
        data["next_deadline"] = next_deadline
    return data


def _create_timeline_event(
    db: Session,
    ticket_id: str,
    event_type: str,
    summary: str,
    actor_id: str | None = None,
    metadata: dict | None = None,
):
    db.add(
        TimelineEvent(
            ticket_id=ticket_id,
            actor_id=actor_id,
            type=event_type,
            summary=summary,
            metadata_json=metadata or {},
        )
    )


def _generate_ref() -> str:
    now_utc = datetime.now()
    return f"OPS-{now_utc.strftime('%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"


def _ensure_ticket_access(ticket: Ticket, user: User) -> None:
    if user.role == "requester":
        if user.agency_id and ticket.agency_id != user.agency_id:
            raise ForbiddenError("You cannot access tickets belonging to another agency")
        if not user.agency_id and ticket.requester_id != user.id:
            raise ForbiddenError("You can only access your own tickets")


@router.get("", response_model=List[TicketRead])
def list_tickets(
    status: Optional[str] = None,
    queue: Optional[str] = None,
    owner_id: Optional[str] = None,
    agency_id: Optional[str] = None,
    tboh: Optional[str] = None,
    include_archived: bool = Query(False, description="T9: include archived tickets in results"),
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

    # T9: exclude archived by default; staff can opt-in
    if not include_archived:
        query = query.filter(Ticket.archived == False)
    # Requesters can never see archived tickets
    if user.role == "requester":
        query = query.filter(Ticket.archived == False)

    if status:
        query = query.filter(Ticket.status == status)
    if queue:
        query = query.filter(Ticket.queue == queue)
    if owner_id:
        query = query.filter(Ticket.owner_id == owner_id)
    if tboh:
        query = query.filter(Ticket.tboh == tboh)

    return query.order_by(Ticket.created_at.desc()).limit(limit).all()


@router.post("", response_model=TicketRead)
def create_ticket(
    payload: TicketCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not settings.validate_tboh(payload.tboh):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid TBOH format. Must match pattern '{settings.TBOH_REGEX}'",
        )

    if payload.priority not in settings.PRIORITIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid priority '{payload.priority}'. Allowed: {settings.PRIORITIES}",
        )

    requester_id = payload.requester_id or user.id
    if requester_id != user.id and user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents and admins may create tickets on behalf of other requesters")

    # Resolve agency
    agency_id = payload.agency_id
    if user.role == "requester" and user.agency_id:
        agency_id = user.agency_id

    agency = db.query(Agency).filter(Agency.id == agency_id).first()
    if agency is None:
        # Check if agency_id was passed as a name or user reference
        agency_by_name = db.query(Agency).filter(Agency.name == agency_id).first()
        if agency_by_name:
            agency_id = agency_by_name.id
        elif user.agency_id:
            agency_id = user.agency_id

    # Automatic Intent Classification if intent is not specified or 'other'
    intent = payload.intent
    intent_source = "manual"
    if not intent or intent == "other":
        suggestion = suggest_intent(payload.title, payload.description, payload.tboh)
        if not suggestion["is_uncertain"] and suggestion["confidence"] >= 0.50:
            intent = str(suggestion["intent"])
            intent_source = "suggested"
        else:
            intent = "other"
            intent_source = "manual"

    # Phase 8C: Smart Intake Gate evaluation
    from opsdesk.backend.app.intake.service import evaluate_smart_intake, process_auto_acknowledge
    intake_score, intake_color, intake_reasons, _ = evaluate_smart_intake(
        db=db,
        title=payload.title.strip(),
        description=payload.description.strip(),
        tboh=payload.tboh.strip(),
        agency_id=agency_id,
        requester_id=requester_id,
        source=payload.source,
    )
    intake_status = "held" if intake_color == "red" else ("flagged" if intake_color == "yellow" else "cleared")
    initial_queue = "intake_held" if intake_color == "red" else (payload.queue or "triage")

    ticket = Ticket(
        ref=_generate_ref(),
        agency_id=agency_id,
        requester_id=requester_id,
        tboh=payload.tboh.strip(),
        title=payload.title.strip(),
        description=payload.description.strip(),
        priority=payload.priority,
        intent=intent,
        intent_source=intent_source,
        region=payload.region or (agency.region if agency else "unknown"),
        status="new",
        owner_id=payload.owner_id,
        queue=initial_queue,
        check_in_at=payload.check_in_at,
        lcd_at=payload.lcd_at,
        due_at=payload.check_in_at if payload.check_in_at else payload.lcd_at,
        source=payload.source,
        intake_status=intake_status,
        intake_score=intake_score,
        intake_color=intake_color,
        intake_reasons=intake_reasons,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    # Log creation timeline and audit event
    _create_timeline_event(
        db,
        ticket.id,
        "ticket.created",
        f"Ticket {ticket.ref} created with priority '{ticket.priority}', intent '{ticket.intent}' ({ticket.intent_source}), intake: {intake_color.upper()} ({intake_score}/100)",
        actor_id=user.id,
        metadata={"title": ticket.title, "priority": ticket.priority, "intent": ticket.intent, "intake_color": intake_color},
    )
    db.add(
        AuditEvent(
            actor_id=user.id,
            action="ticket.create",
            object_type="ticket",
            object_id=ticket.id,
            metadata_json={"ref": ticket.ref, "tboh": ticket.tboh, "intake_color": intake_color},
        )
    )
    db.commit()

    # Automatically evaluate L1 and L2 linking rules
    evaluate_and_create_links(db, ticket)

    # Automatically evaluate routing if ticket is cleared and has no explicit owner
    if intake_color != "red" and not payload.owner_id:
        route_ticket(db, ticket, actor_id=user.id)

    # Automatically initialize SLA state, urgency score and due date (OT12 / Phase 8A)
    update_ticket_sla(db, ticket)

    # Automatically tag themes based on rules (OT16)
    from opsdesk.backend.app.insights.service import auto_tag_ticket_themes
    auto_tag_ticket_themes(db, ticket)

    # Phase 8D: Smart Auto-Acknowledge if cleared/flagged
    if intake_color != "red":
        process_auto_acknowledge(db, ticket)

    db.refresh(ticket)
    return _ticket_payload(ticket, db)


@router.get("/changes")
def get_ticket_changes(
    updated_since: Optional[str] = Query(None, description="ISO datetime to check for changes since"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    T8: Near-real-time change detection endpoint.

    Returns count and IDs of tickets changed since the given timestamp.
    Used for polling-based real-time updates without fetching full ticket data.
    """
    if updated_since:
        try:
            since_dt = datetime.fromisoformat(updated_since.replace('Z', '+00:00'))
            since_dt = since_dt.replace(tzinfo=None)
        except (ValueError, AttributeError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid datetime format. Use ISO format: 2026-12-16T10:30:00"
            )
    else:
        from datetime import timedelta
        since_dt = utcnow() - timedelta(seconds=30)

    query = db.query(Ticket).filter(Ticket.updated_at > since_dt)

    if user.role == "requester":
        if not user.agency_id:
            raise ForbiddenError("Requester must belong to an agency")
        query = query.filter(Ticket.agency_id == user.agency_id)
    # Agents/lead/admin see everything accessible to them

    changed_tickets = query.order_by(Ticket.updated_at.desc()).all()
    ticket_ids = [t.id for t in changed_tickets]

    return {
        "count": len(ticket_ids),
        "ticket_ids": ticket_ids,
        "timestamp": utcnow().isoformat(),
        "updated_since": since_dt.isoformat()
    }


@router.get("/{ticket_id}")
def get_ticket(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    _ensure_ticket_access(ticket, user)
    return _ticket_payload(ticket, db)


@router.patch("/{ticket_id}/status", response_model=TicketRead)
def update_ticket_status(
    ticket_id: str,
    payload: TicketStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents and managers may update ticket status")
    _ensure_ticket_access(ticket, user)

    current_status = ticket.status
    target_status = payload.status.lower()

    if target_status not in ALLOWED_STATUS_TRANSITIONS.get(current_status, set()):
        raise ConflictError(
            f"Invalid status transition: cannot move from '{current_status}' to '{target_status}'. Allowed next states: {list(ALLOWED_STATUS_TRANSITIONS.get(current_status, set()))}"
        )

    ticket.status = target_status
    if target_status == "closed":
        ticket.closed_at = utcnow()
    elif current_status == "closed" and target_status == "open":
        ticket.closed_at = None
    ticket.updated_at = utcnow()

    _create_timeline_event(
        db,
        ticket.id,
        "ticket.status_changed",
        f"Status changed from {current_status} to {target_status}",
        actor_id=user.id,
        metadata={"from": current_status, "to": target_status},
    )
    db.add(
        AuditEvent(
            actor_id=user.id,
            action="ticket.status_changed",
            object_type="ticket",
            object_id=ticket.id,
            metadata_json={"from": current_status, "to": target_status},
        )
    )
    db.commit()
    db.refresh(ticket)
    return _ticket_payload(ticket)


@router.get("/{ticket_id}/timeline", response_model=List[TimelineEventRead])
def get_ticket_timeline(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    _ensure_ticket_access(ticket, user)

    events = (
        db.query(TimelineEvent)
        .filter(TimelineEvent.ticket_id == ticket_id)
        .order_by(TimelineEvent.created_at.asc())
        .all()
    )
    return events


@router.get("/{ticket_id}/links", response_model=List[TicketLinkRead])
def get_ticket_links(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    _ensure_ticket_access(ticket, user)

    links = db.query(TicketLink).filter(TicketLink.ticket_id == ticket_id).all()
    result = []
    for l in links:
        linked_ticket = db.query(Ticket).filter(Ticket.id == l.linked_ticket_id).first()
        result.append(
            TicketLinkRead(
                id=l.id,
                ticket_id=l.ticket_id,
                linked_ticket_id=l.linked_ticket_id,
                rule=l.rule,
                strength=l.strength,
                similarity=l.similarity,
                created_by=l.created_by,
                created_at=l.created_at,
                linked_ref=linked_ticket.ref if linked_ticket else None,
                linked_title=linked_ticket.title if linked_ticket else None,
                linked_tboh=linked_ticket.tboh if linked_ticket else None,
                linked_status=linked_ticket.status if linked_ticket else None,
                linked_priority=linked_ticket.priority if linked_ticket else None,
                linked_intent=linked_ticket.intent if linked_ticket else None,
            )
        )
    return result


@router.get("/{ticket_id}/suggested-links", response_model=List[dict])
def get_ticket_suggested_links(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    _ensure_ticket_access(ticket, user)

    return get_suggested_links(db, ticket)


@router.post("/{ticket_id}/links", response_model=dict)
def manual_create_ticket_link(
    ticket_id: str,
    payload: TicketLinkCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents and managers may manually link tickets")
    _ensure_ticket_access(ticket, user)

    linked = db.query(Ticket).filter(Ticket.id == payload.linked_ticket_id).first()
    if linked is None:
        raise NotFoundError("Linked ticket not found")
    _ensure_ticket_access(linked, user)

    # Avoid duplicate link
    existing = (
        db.query(TicketLink)
        .filter(TicketLink.ticket_id == ticket_id, TicketLink.linked_ticket_id == payload.linked_ticket_id)
        .first()
    )
    if existing:
        return {"status": "already_linked", "link_id": existing.id}

    link_a = TicketLink(
        ticket_id=ticket_id,
        linked_ticket_id=payload.linked_ticket_id,
        rule=payload.rule or "manual",
        strength=payload.strength or "medium",
        similarity=payload.similarity,
        created_by=user.id,
    )
    link_b = TicketLink(
        ticket_id=payload.linked_ticket_id,
        linked_ticket_id=ticket_id,
        rule=payload.rule or "manual",
        strength=payload.strength or "medium",
        similarity=payload.similarity,
        created_by=user.id,
    )
    db.add_all([link_a, link_b])

    _create_timeline_event(
        db,
        ticket_id,
        "ticket.linked",
        f"Manually linked to ticket {linked.ref} ({payload.rule})",
        actor_id=user.id,
        metadata={"linked_ref": linked.ref, "rule": payload.rule},
    )
    _create_timeline_event(
        db,
        linked.id,
        "ticket.linked",
        f"Manually linked to ticket {ticket.ref} ({payload.rule})",
        actor_id=user.id,
        metadata={"linked_ref": ticket.ref, "rule": payload.rule},
    )
    db.add(
        AuditEvent(
            actor_id=user.id,
            action="ticket.manual_link",
            object_type="ticket_link",
            object_id=link_a.id,
            metadata_json={"ticket_a": ticket.ref, "ticket_b": linked.ref},
        )
    )
    db.commit()
    return {"status": "linked", "link_id": link_a.id}


@router.delete("/{ticket_id}/links/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
def unlink_ticket(
    ticket_id: str,
    link_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents and managers may unlink tickets")
    _ensure_ticket_access(ticket, user)

    link = db.query(TicketLink).filter(TicketLink.id == link_id).first()
    if link is None:
        # Check by linked_ticket_id
        link = (
            db.query(TicketLink)
            .filter(TicketLink.ticket_id == ticket_id, TicketLink.linked_ticket_id == link_id)
            .first()
        )
    if link is None:
        raise NotFoundError("Link not found")

    linked_ticket = db.query(Ticket).filter(Ticket.id == link.linked_ticket_id).first()
    linked_ref = linked_ticket.ref if linked_ticket else link.linked_ticket_id

    # Remove reciprocal link as well
    reciprocal = (
        db.query(TicketLink)
        .filter(TicketLink.ticket_id == link.linked_ticket_id, TicketLink.linked_ticket_id == ticket_id)
        .first()
    )

    db.delete(link)
    if reciprocal:
        db.delete(reciprocal)

    _create_timeline_event(
        db,
        ticket_id,
        "ticket.unlinked",
        f"Unlinked from ticket {linked_ref}",
        actor_id=user.id,
        metadata={"linked_ticket_id": link.linked_ticket_id},
    )
    if linked_ticket:
        _create_timeline_event(
            db,
            linked_ticket.id,
            "ticket.unlinked",
            f"Unlinked from ticket {ticket.ref}",
            actor_id=user.id,
            metadata={"linked_ticket_id": ticket_id},
        )

    db.add(
        AuditEvent(
            actor_id=user.id,
            action="ticket.unlink",
            object_type="ticket_link",
            object_id=link_id,
            metadata_json={"ticket_id": ticket_id, "linked_ticket_id": link.linked_ticket_id},
        )
    )
    db.commit()


@router.post("/{ticket_id}/assign", response_model=TicketRead)
def assign_ticket_endpoint(
    ticket_id: str,
    payload: TicketAssignment,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents and managers may assign tickets")

    try:
        updated = assign_ticket_owner(db, ticket, payload.owner_id, actor=user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _ticket_payload(updated, db)


@router.post("/{ticket_id}/unassign", response_model=TicketRead)
def unassign_ticket_endpoint(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents and managers may unassign tickets")

    updated = assign_ticket_owner(db, ticket, None, actor=user)
    return _ticket_payload(updated, db)


@router.post("/{ticket_id}/transfer", response_model=TicketTransferResponse)
def transfer_ticket_endpoint(
    ticket_id: str,
    payload: TicketTransferRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents and managers may transfer tickets")

    try:
        response = transfer_ticket_and_review(
            db=db,
            ticket=ticket,
            new_owner_id=payload.new_owner_id,
            note=payload.note,
            actor=user,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return response


@router.post("/{ticket_id}/escalate", response_model=TicketRead)
def escalate_ticket_endpoint(
    ticket_id: str,
    payload: EscalateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Escalates ticket to an Escalation Manager with reason code and operational note (OT14)."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents and managers may escalate tickets")

    try:
        updated_ticket, _ = escalate_ticket_operation(
            db=db,
            ticket=ticket,
            reason_code=payload.reason_code,
            note=payload.note,
            manager_id=payload.manager_id,
            actor=user,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _ticket_payload(updated_ticket, db)


@router.post("/{ticket_id}/escalation/return", response_model=TicketRead)
def return_escalation_endpoint(
    ticket_id: str,
    payload: ReturnEscalationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Returns an escalated ticket from the manager queue back to operations (OT14)."""
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"escalation_manager", "lead", "admin"}:
        raise ForbiddenError("Only Escalation Managers and Leads may return tickets to operations")

    try:
        updated_ticket = return_ticket_from_escalation(
            db=db,
            ticket=ticket,
            note=payload.note,
            actor=user,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _ticket_payload(updated_ticket, db)


@router.patch("/{ticket_id}/assign", response_model=TicketRead)
def assign_ticket_patch(
    ticket_id: str,
    payload: TicketAssignment,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return assign_ticket_endpoint(ticket_id, payload, db, user)


@router.get("/ref/{ref}", response_model=TicketRead)
def get_ticket_by_ref(
    ref: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.ref == ref).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    _ensure_ticket_access(ticket, user)
    return _ticket_payload(ticket)


# -------------------------------------------------------------
# Ticket Themes Endpoints (OT16)
# -------------------------------------------------------------

@router.get("/{ticket_id}/themes")
def get_ticket_themes_endpoint(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found")
    _ensure_ticket_access(ticket, user)

    from opsdesk.backend.app.insights.service import get_ticket_themes
    themes = get_ticket_themes(db, ticket.id)
    return [{"id": t.id, "name": t.name, "product_or_bug_link": t.product_or_bug_link} for t in themes]


@router.post("/{ticket_id}/themes")
def add_ticket_theme_endpoint(
    ticket_id: str,
    payload: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only operational roles can tag themes")

    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found")

    theme_name = payload.get("theme_name")
    if not theme_name or not isinstance(theme_name, str) or not theme_name.strip():
        raise HTTPException(status_code=400, detail="theme_name is required")

    from opsdesk.backend.app.insights.service import tag_ticket
    tag_ticket(db, ticket.id, theme_name.strip())

    _create_timeline_event(
        db,
        ticket.id,
        "theme.added",
        f"Theme '{theme_name.strip()}' tagged by {user.name}",
        actor_id=user.id,
        metadata={"theme_name": theme_name.strip()},
    )
    db.commit()

    from opsdesk.backend.app.insights.service import get_ticket_themes
    themes = get_ticket_themes(db, ticket.id)
    return [{"id": t.id, "name": t.name, "product_or_bug_link": t.product_or_bug_link} for t in themes]


@router.delete("/{ticket_id}/themes/{theme_id}")
def remove_ticket_theme_endpoint(
    ticket_id: str,
    theme_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only operational roles can remove themes")

    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found")

    from opsdesk.backend.app.insights.service import untag_ticket
    removed = untag_ticket(db, ticket.id, theme_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Theme tag not found on this ticket")

    _create_timeline_event(
        db,
        ticket.id,
        "theme.removed",
        f"Theme tag removed by {user.name}",
        actor_id=user.id,
        metadata={"theme_id": theme_id},
    )
    db.commit()
    return {"status": "ok", "message": "Theme removed"}
