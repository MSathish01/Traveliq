from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import case, func

from opsdesk.backend.app.auth_access.dependencies import get_current_user, require_roles
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.models import SlaState, Ticket, TicketLink, User
from opsdesk.backend.app.routing.service import (
    assign_ticket_owner,
    evaluate_routing,
    get_routing_config,
    route_ticket,
    update_routing_config,
)
from opsdesk.backend.app.tickets.schemas import TicketRead

router = APIRouter(prefix="/routing", tags=["routing"])
queues_router = APIRouter(prefix="/queues", tags=["queues"])


class AgentAvailabilityUpdate(BaseModel):
    availability: Optional[str] = Field(None, pattern=r"^(online|away|offline)$")
    capacity: Optional[int] = Field(None, ge=1, le=50)
    skills: Optional[List[str]] = None
    shift_start: Optional[str] = Field(None, pattern=r"^\d{2}:\d{2}$")
    shift_end: Optional[str] = Field(None, pattern=r"^\d{2}:\d{2}$")


class RoutingConfigUpdate(BaseModel):
    region_weight: Optional[int] = Field(None, ge=0, le=100)
    availability_weight: Optional[int] = Field(None, ge=0, le=100)
    capacity_weight: Optional[int] = Field(None, ge=0, le=100)
    skill_weight: Optional[int] = Field(None, ge=0, le=100)


PRIORITY_ORDER = case(
    (Ticket.priority == "urgent", 0),
    (Ticket.priority == "high", 1),
    (Ticket.priority == "normal", 2),
    (Ticket.priority == "low", 3),
    else_=4,
)


def enrich_ticket_read(ticket: Ticket, db: Session) -> TicketRead:
    owner_name = None
    if ticket.owner_id:
        owner = db.query(User).filter(User.id == ticket.owner_id).first()
        if owner:
            owner_name = owner.name

    from opsdesk.backend.app.sla.service import get_current_time

    sla_rec = db.query(SlaState).filter(SlaState.ticket_id == ticket.id).first()
    sla_state_val = sla_rec.state if sla_rec else None
    remaining_mins = None
    if sla_rec:
        now = get_current_time()
        remaining_mins = max(0, int((sla_rec.due_at - now).total_seconds() / 60))

    data = {
        "id": ticket.id,
        "ref": ticket.ref,
        "agency_id": ticket.agency_id,
        "requester_id": ticket.requester_id,
        "tboh": ticket.tboh,
        "title": ticket.title,
        "description": ticket.description,
        "priority": ticket.priority,
        "intent": ticket.intent,
        "intent_source": ticket.intent_source,
        "region": ticket.region,
        "status": ticket.status,
        "owner_id": ticket.owner_id,
        "owner_name": owner_name,
        "queue": ticket.queue,
        "routing_reason": ticket.routing_reason,
        "check_in_at": ticket.check_in_at,
        "lcd_at": ticket.lcd_at,
        "due_at": ticket.due_at,
        "sla_state": sla_state_val,
        "sla_time_remaining_minutes": remaining_mins,
        "urgency_score": ticket.urgency_score or (sla_rec.urgency_score if sla_rec else 0),
        "urgency_breakdown": ticket.urgency_breakdown or {},
        "save_window_active": ticket.save_window_active or False,
        "save_window_breach_minutes": ticket.save_window_breach_minutes,
        "source": ticket.source or "web_form",
        "intake_status": ticket.intake_status or "cleared",
        "intake_score": ticket.intake_score or 0,
        "intake_color": ticket.intake_color or "green",
        "intake_reasons": ticket.intake_reasons or [],
        "ack_sent": ticket.ack_sent or False,
        "ack_skipped_reason": ticket.ack_skipped_reason,
        "created_at": ticket.created_at,
        "updated_at": ticket.updated_at,
        "closed_at": ticket.closed_at,
    }
    return TicketRead(**data)


# -------------------------------------------------------------
# Routing Engine Endpoints
# -------------------------------------------------------------

@router.get("/config")
def read_routing_config(
    current_user: User = Depends(get_current_user),
) -> Dict[str, int]:
    return get_routing_config()


@router.put("/config")
def set_routing_config(
    payload: RoutingConfigUpdate,
    current_user: User = Depends(require_roles("lead", "admin")),
) -> Dict[str, int]:
    weights = {k: v for k, v in payload.model_dump().items() if v is not None}
    return update_routing_config(weights)


@router.post("/tickets/{ticket_id}/route")
def route_ticket_endpoint(
    ticket_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agent", "lead", "admin")),
) -> Dict[str, Any]:
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    
    ticket, decision = route_ticket(db, ticket, actor_id=current_user.id)
    return {
        "status": ticket.queue,
        "ticket_id": ticket.id,
        "owner_id": ticket.owner_id,
        "score": decision.score,
        "reason": decision.reason,
    }


@router.patch("/agents/{agent_id}/availability")
def update_agent_availability(
    agent_id: str,
    payload: AgentAvailabilityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agent", "lead", "admin")),
):
    if current_user.role == "agent" and current_user.id != agent_id:
        raise HTTPException(status_code=403, detail="Agents can only change their own availability")

    agent = db.query(User).filter(User.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found.")

    if payload.availability is not None:
        agent.availability = payload.availability
    if payload.capacity is not None:
        agent.capacity = payload.capacity
    if payload.skills is not None:
        agent.skills = payload.skills
    if payload.shift_start is not None:
        agent.shift_start = payload.shift_start
    if payload.shift_end is not None:
        agent.shift_end = payload.shift_end

    db.commit()
    db.refresh(agent)
    return {
        "id": agent.id,
        "name": agent.name,
        "availability": agent.availability,
        "capacity": agent.capacity,
        "skills": agent.skills,
        "shift_start": agent.shift_start,
        "shift_end": agent.shift_end,
    }


@router.get("/workload")
def get_agent_workload(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agent", "escalation_manager", "lead", "admin")),
) -> List[Dict[str, Any]]:
    """Returns real-time agent workload and capacity utilization computed from the database."""
    from sqlalchemy import func

    agents = (
        db.query(User)
        .filter(User.role == "agent", User.active == True)
        .order_by(User.name.asc())
        .all()
    )
    counts_rows = (
        db.query(Ticket.owner_id, func.count(Ticket.id))
        .filter(
            Ticket.owner_id.isnot(None),
            Ticket.status.notin_(["resolved", "closed"]),
            Ticket.archived == False,
        )
        .group_by(Ticket.owner_id)
        .all()
    )
    load_by_agent = {owner_id: cnt for owner_id, cnt in counts_rows}

    result: List[Dict[str, Any]] = []
    for agent in agents:
        active_tickets = load_by_agent.get(agent.id, 0)
        cap = agent.capacity or 1
        utilization_pct = round(min(100.0, (active_tickets / cap) * 100.0), 1)
        result.append(
            {
                "id": agent.id,
                "name": agent.name,
                "email": agent.email,
                "regions": agent.regions or [],
                "skills": agent.skills or [],
                "availability": agent.availability,
                "capacity": agent.capacity,
                "active_tickets": active_tickets,
                "utilization_pct": utilization_pct,
            }
        )
    return result


# -------------------------------------------------------------
# Queues Endpoints (OT08 - 5 Queue Views)
# -------------------------------------------------------------

@queues_router.get("")
def get_all_queues(
    region: Optional[str] = None,
    intent: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agent", "lead", "escalation_manager", "admin")),
) -> Dict[str, List[TicketRead]]:
    """
    Returns tickets partitioned into the 5 core operational queue tabs (OT08):
    1. triage: unassigned tickets
    2. my_queue: assigned to current authenticated agent
    3. by_region: sorted by region (or filtered by region)
    4. by_intent: sorted by intent (or filtered by intent)
    5. linked_cases: tickets having at least one link
    All queues ordered by priority (urgent -> high -> normal -> low), then created_at ASC.
    """
    base_query = db.query(Ticket).filter(
        Ticket.status != "closed",
        Ticket.intake_status != "held",
        Ticket.archived == False,  # T9: exclude archived tickets from hot queues
    )

    # 1. Triage Queue (unassigned)
    triage_tickets = (
        base_query.filter(Ticket.owner_id.is_(None))
        .order_by(PRIORITY_ORDER, Ticket.urgency_score.desc(), Ticket.created_at.asc())
        .limit(500)
        .all()
    )

    # 2. My Queue
    my_tickets = (
        base_query.filter(Ticket.owner_id == current_user.id)
        .order_by(PRIORITY_ORDER, Ticket.urgency_score.desc(), Ticket.created_at.asc())
        .limit(500)
        .all()
    )

    # 3. By Region
    region_query = base_query
    if region:
        region_query = region_query.filter(Ticket.region == region)
    region_tickets = (
        region_query.order_by(Ticket.region.asc(), PRIORITY_ORDER, Ticket.urgency_score.desc(), Ticket.created_at.asc())
        .limit(500)
        .all()
    )

    # 4. By Intent
    intent_query = base_query
    if intent:
        intent_query = intent_query.filter(Ticket.intent == intent)
    intent_tickets = (
        intent_query.order_by(Ticket.intent.asc(), PRIORITY_ORDER, Ticket.urgency_score.desc(), Ticket.created_at.asc())
        .limit(500)
        .all()
    )

    # 5. Linked Cases Queue
    linked_ids_subquery = (
        db.query(TicketLink.ticket_id).union(db.query(TicketLink.linked_ticket_id))
    )
    linked_tickets = (
        base_query.filter(Ticket.id.in_(linked_ids_subquery))
        .order_by(PRIORITY_ORDER, Ticket.urgency_score.desc(), Ticket.created_at.asc())
        .limit(500)
        .all()
    )

    # 6. Escalation Queue (Phase 5)
    escalation_tickets = (
        base_query.filter((Ticket.status == "escalated") | (Ticket.queue == "escalation"))
        .order_by(PRIORITY_ORDER, Ticket.urgency_score.desc(), Ticket.created_at.asc())
        .limit(500)
        .all()
    )

    return {
        "triage": [enrich_ticket_read(t, db) for t in triage_tickets],
        "my_queue": [enrich_ticket_read(t, db) for t in my_tickets],
        "by_region": [enrich_ticket_read(t, db) for t in region_tickets],
        "by_intent": [enrich_ticket_read(t, db) for t in intent_tickets],
        "linked_cases": [enrich_ticket_read(t, db) for t in linked_tickets],
        "escalation": [enrich_ticket_read(t, db) for t in escalation_tickets],
    }
