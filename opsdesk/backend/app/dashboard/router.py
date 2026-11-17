"""Lead & Operational Dashboard Summary Router for Phase 7 (OT20/OT25).

Aggregates real-time ticket queues, SLA compliance health, priority breakdown,
and critical urgent travel items across all operations.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from opsdesk.backend.app.auth_access.dependencies import require_roles
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.models import (
    Agency,
    Escalation,
    SlaState,
    Ticket,
    User,
)
from opsdesk.backend.app.sla.service import get_current_time

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("agent", "escalation_manager", "lead", "admin")),
) -> Dict[str, Any]:
    """Returns aggregated real-time operational metrics for the Lead & Agent Dashboard."""
    now = get_current_time()

    # 1. Queue Counts
    total_active = db.query(Ticket).filter(Ticket.status != "closed").count()
    triage_count = db.query(Ticket).filter(Ticket.status != "closed", Ticket.owner_id.is_(None)).count()
    assigned_count = db.query(Ticket).filter(Ticket.status != "closed", Ticket.owner_id.is_not(None)).count()
    escalated_count = db.query(Ticket).filter(Ticket.status == "escalated").count()
    resolved_count = db.query(Ticket).filter(Ticket.status == "resolved").count()
    closed_count = db.query(Ticket).filter(Ticket.status == "closed").count()
    my_queue_count = db.query(Ticket).filter(Ticket.status != "closed", Ticket.owner_id == current_user.id).count()

    # 2. SLA Health Breakdown
    # Active tickets' SLA states
    from sqlalchemy import select
    active_ticket_select = select(Ticket.id).filter(Ticket.status != "closed")
    sla_query = db.query(SlaState.state, func.count(SlaState.ticket_id)).filter(
        SlaState.ticket_id.in_(active_ticket_select)
    ).group_by(SlaState.state).all()

    sla_counts = {"on_track": 0, "at_risk": 0, "breached": 0}
    for state_val, count_val in sla_query:
        if state_val in sla_counts:
            sla_counts[state_val] = count_val

    # 3. Priority Breakdown (active tickets)
    prio_query = db.query(Ticket.priority, func.count(Ticket.id)).filter(
        Ticket.status != "closed"
    ).group_by(Ticket.priority).all()
    priority_counts = {"urgent": 0, "high": 0, "normal": 0, "low": 0}
    for prio_val, count_val in prio_query:
        if prio_val in priority_counts:
            priority_counts[prio_val] = count_val

    # 4. Regional Breakdown (active tickets)
    region_query = db.query(Ticket.region, func.count(Ticket.id)).filter(
        Ticket.status != "closed"
    ).group_by(Ticket.region).all()
    regional_counts = {r_val: c_val for r_val, c_val in region_query if r_val}

    # 5. Critical Urgent Items (Urgent priority or check-in within next 24 hours)
    urgent_tickets = (
        db.query(Ticket)
        .filter(
            Ticket.status != "closed",
            (Ticket.priority == "urgent") | (
                (Ticket.check_in_at.is_not(None)) & (Ticket.check_in_at <= now + timedelta(hours=24))
            ),
        )
        .order_by(Ticket.created_at.asc())
        .limit(5)
        .all()
    )

    urgent_list = []
    for t in urgent_tickets:
        sla = db.query(SlaState).filter(SlaState.ticket_id == t.id).first()
        owner = db.query(User).filter(User.id == t.owner_id).first() if t.owner_id else None
        urgent_list.append({
            "id": t.id,
            "ref": t.ref,
            "tboh": t.tboh,
            "title": t.title,
            "priority": t.priority,
            "status": t.status,
            "region": t.region,
            "owner_name": owner.name if owner else "Unassigned",
            "sla_state": sla.state if sla else "on_track",
            "check_in_at": t.check_in_at.isoformat() if t.check_in_at else None,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        })

    # 6. Active Escalations
    active_escalations = (
        db.query(Escalation, Ticket, User)
        .join(Ticket, Ticket.id == Escalation.ticket_id)
        .outerjoin(User, User.id == Escalation.manager_id)
        .filter(Ticket.status == "escalated")
        .order_by(Escalation.created_at.desc())
        .limit(5)
        .all()
    )

    escalation_list = [
        {
            "escalation_id": esc.id,
            "ticket_id": t.id,
            "ref": t.ref,
            "tboh": t.tboh,
            "title": t.title,
            "priority": t.priority,
            "region": t.region,
            "manager_name": mgr.name if mgr else "Unassigned Manager",
            "reason_code": esc.reason_code,
            "note": esc.note,
            "created_at": esc.created_at.isoformat() if esc.created_at else None,
        }
        for esc, t, mgr in active_escalations
    ]

    return {
        "timestamp": now.isoformat(),
        "queue_counts": {
            "total_active": total_active,
            "triage": triage_count,
            "assigned": assigned_count,
            "my_queue": my_queue_count,
            "escalated": escalated_count,
            "resolved": resolved_count,
            "closed": closed_count,
        },
        "sla_health": sla_counts,
        "priority_breakdown": priority_counts,
        "regional_breakdown": regional_counts,
        "urgent_items": urgent_list,
        "active_escalations": escalation_list,
    }
