from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError, NotFoundError
from opsdesk.backend.app.core.models import AuditEvent, Escalation, SlaState, Ticket, User

router = APIRouter(prefix="/sla")

BASE_WINDOWS = {"urgent": 240, "high": 480, "normal": 1440, "low": 2880}


def _calculate_sla(ticket: Ticket) -> dict:
    minutes = BASE_WINDOWS.get(ticket.priority, 1440)
    if ticket.check_in_at or ticket.lcd_at:
        target = min(d for d in [ticket.check_in_at, ticket.lcd_at] if d is not None)
        delta = (target - datetime.utcnow()).total_seconds() / 60
        if delta < 24 * 60:
            minutes = int(minutes * 0.25)
        elif delta < 72 * 60:
            minutes = int(minutes * 0.5)
        elif delta < 7 * 24 * 60:
            minutes = int(minutes * 0.75)
    minutes = max(minutes, 30)
    due = datetime.utcnow() + timedelta(minutes=minutes)
    state = "on_track"
    if ticket.status == "escalated":
        state = "breached"
    return {"window_minutes": minutes, "due_at": due, "state": state, "urgency_score": minutes}


@router.get("/tickets")
def list_sla(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role not in {"agent", "escalation_manager", "lead", "admin"}:
        raise ForbiddenError("Only operational roles can view SLA")
    tickets = db.query(Ticket).all()
    rows = []
    for t in tickets:
        calc = _calculate_sla(t)
        rows.append({"ticket_id": t.id, "priority": t.priority, "status": t.status, "due_at": calc["due_at"].isoformat(), "state": calc["state"]})
    return rows


@router.post("/tickets/{ticket_id}/escalate")
def escalate_ticket(ticket_id: str, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only operational roles can escalate tickets")
    ticket.status = "escalated"
    ticket.queue = "escalation_manager"
    ticket.owner_id = payload.get("manager_id") or ticket.owner_id
    escalation = Escalation(ticket_id=ticket.id, from_owner_id=ticket.owner_id, manager_id=payload.get("manager_id"), reason_code=payload.get("reason_code", "sla"), note=payload.get("note"))
    db.add(escalation)
    db.add(AuditEvent(actor_id=user.id, action="ticket.escalate", object_type="ticket", object_id=ticket.id, metadata_json={"reason": escalation.reason_code}))
    db.commit()
    return {"status": "escalated", "ticket_id": ticket.id, "queue": ticket.queue}
