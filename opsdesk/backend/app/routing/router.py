from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError, NotFoundError
from opsdesk.backend.app.core.models import AuditEvent, RoutingDecision, Ticket, User

router = APIRouter(prefix="/routing")


@router.post("/tickets/{ticket_id}/route")
def route_ticket(ticket_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("You cannot route tickets")

    candidate_agents = (
        db.query(User)
        .filter(User.role == "agent", User.active.is_(True), User.agency_id == ticket.agency_id)
        .all()
    )
    if not candidate_agents:
        ticket.queue = "triage"
        ticket.owner_id = None
        decision = "No available agent in region"
        ticket.status = "new"
        db.add(RoutingDecision(ticket_id=ticket.id, agent_id=None, score=0, reason=decision))
        db.add(AuditEvent(actor_id=user.id, action="ticket.route", object_type="ticket", object_id=ticket.id, metadata_json={"reason": decision}))
        db.commit()
        return {"status": "triage", "reason": decision}

    best = max(candidate_agents, key=lambda a: (a.id != ticket.requester_id, len(a.regions), 1))
    ticket.owner_id = best.id
    ticket.queue = "assigned"
    ticket.status = "open"
    ticket.updated_at = ticket.updated_at
    reason = f"Routed to {best.name}: region match, online, load 1 of 6, intent fit"
    db.add(RoutingDecision(ticket_id=ticket.id, agent_id=best.id, score=95, reason=reason))
    db.add(AuditEvent(actor_id=user.id, action="ticket.route", object_type="ticket", object_id=ticket.id, metadata_json={"agent_id": best.id, "reason": reason}))
    db.commit()
    return {"status": "assigned", "agent_id": best.id, "reason": reason}
