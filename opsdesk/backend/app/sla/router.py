from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError, NotFoundError
from opsdesk.backend.app.core.models import (
    Escalation,
    RegionCalendar,
    SlaState,
    Ticket,
    User,
)
from opsdesk.backend.app.sla.schemas import (
    EscalationRead,
    RegionHolidayCreate,
    RegionHolidayRead,
    SimulationClockAdvance,
    SimulationClockState,
    SlaStatusRead,
)
from opsdesk.backend.app.sla.service import (
    advance_simulation_clock,
    calculate_sla_window,
    compute_sla_state,
    get_current_time,
    get_simulation_offset,
    recalculate_all_open_slas,
    reset_simulation_clock,
    update_ticket_sla,
)

router = APIRouter(prefix="/sla", tags=["SLA & Escalations"])


@router.get("/clock", response_model=SimulationClockState)
def get_clock_state():
    """Returns the current simulation clock time and offset (in minutes)."""
    now = get_current_time()
    offset = get_simulation_offset()
    return SimulationClockState(
        current_simulated_time=now.isoformat(),
        offset_minutes=offset,
    )


@router.post("/clock/advance", response_model=SimulationClockState)
def advance_clock(
    payload: SimulationClockAdvance,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Moves the simulation clock forward by X minutes and recomputes all active SLA states (Journey D)."""
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only operational roles can control the simulation clock.")

    advance_simulation_clock(payload.minutes)
    recalculate_all_open_slas(db)

    now = get_current_time()
    offset = get_simulation_offset()
    return SimulationClockState(
        current_simulated_time=now.isoformat(),
        offset_minutes=offset,
    )


@router.post("/clock/reset", response_model=SimulationClockState)
def reset_clock(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Resets the simulation clock back to real UTC time and recomputes active SLA states."""
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only operational roles can reset the simulation clock.")

    reset_simulation_clock()
    recalculate_all_open_slas(db)

    now = get_current_time()
    return SimulationClockState(
        current_simulated_time=now.isoformat(),
        offset_minutes=0,
    )


@router.get("/tickets/{ticket_id}", response_model=SlaStatusRead)
def get_ticket_sla_status(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")

    if user.role == "requester":
        if not user.agency_id or ticket.agency_id != user.agency_id:
            raise ForbiddenError("Access forbidden to tickets of other agencies.")

    sla = update_ticket_sla(db, ticket)
    now = get_current_time()

    total_window_seconds = max((sla.due_at - sla.start_at).total_seconds(), 60.0)
    elapsed_seconds = (now - sla.start_at).total_seconds()
    percent = round((elapsed_seconds / total_window_seconds) * 100.0, 1) if elapsed_seconds > 0 else 0.0

    rem_seconds = (sla.due_at - now).total_seconds()
    rem_minutes = int(rem_seconds / 60) if rem_seconds > 0 else 0

    return SlaStatusRead(
        ticket_id=ticket.id,
        window_minutes=sla.window_minutes,
        start_at=sla.start_at,
        due_at=sla.due_at,
        state=sla.state,  # type: ignore
        urgency_score=sla.urgency_score,
        percent_consumed=percent,
        time_remaining_minutes=rem_minutes,
        urgency_breakdown=ticket.urgency_breakdown or {},
        save_window_active=ticket.save_window_active or False,
        save_window_breach_minutes=ticket.save_window_breach_minutes,
    )


@router.get("/tickets")
def list_sla_status(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Returns SLA status for all active tickets."""
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only operational roles can inspect the global SLA state.")

    tickets = (
        db.query(Ticket)
        .filter(Ticket.status.in_(["new", "open", "pending", "escalated"]))
        .all()
    )
    now = get_current_time()
    rows = []
    for t in tickets:
        sla = update_ticket_sla(db, t)
        total_window_seconds = max((sla.due_at - sla.start_at).total_seconds(), 60.0)
        elapsed_seconds = (now - sla.start_at).total_seconds()
        percent = round((elapsed_seconds / total_window_seconds) * 100.0, 1) if elapsed_seconds > 0 else 0.0
        rem_seconds = (sla.due_at - now).total_seconds()
        rem_minutes = int(rem_seconds / 60) if rem_seconds > 0 else 0
        rows.append({
            "ticket_id": t.id,
            "ref": t.ref,
            "title": t.title,
            "priority": t.priority,
            "status": t.status,
            "region": t.region,
            "state": sla.state,
            "window_minutes": sla.window_minutes,
            "percent_consumed": percent,
            "due_at": sla.due_at.isoformat(),
            "time_remaining_minutes": rem_minutes,
            "urgency_score": sla.urgency_score,
        })
    return rows


@router.post("/recalculate")
def trigger_recalculate(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only operational roles may trigger SLA recalculation.")
    results = recalculate_all_open_slas(db)
    return {"recalculated_count": len(results), "items": results}


@router.post("/holidays", response_model=RegionHolidayRead, status_code=status.HTTP_201_CREATED)
def add_holiday(
    payload: RegionHolidayCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Adds a regional holiday date that is automatically skipped by the SLA engine (OT12)."""
    if user.role not in {"lead", "admin"}:
        raise ForbiddenError("Only leads and admins may configure regional holiday calendars.")

    holiday = RegionCalendar(
        region=payload.region,
        date_value=payload.date_value,
        label=payload.label,
    )
    db.add(holiday)
    db.commit()
    db.refresh(holiday)
    return holiday


@router.get("/holidays", response_model=List[RegionHolidayRead])
def list_holidays(
    region: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = db.query(RegionCalendar)
    if region:
        query = query.filter(RegionCalendar.region == region)
    return query.order_by(RegionCalendar.date_value.asc()).all()


@router.get("/escalations", response_model=List[EscalationRead])
def list_active_escalations(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Lists escalations for Escalation Managers and Leads (OT14)."""
    if user.role not in {"escalation_manager", "lead", "admin", "agent"}:
        raise ForbiddenError("Only operational staff may view the escalation queue.")

    rows = (
        db.query(Escalation)
        .order_by(Escalation.created_at.desc())
        .limit(100)
        .all()
    )
    results = []
    for r in rows:
        from_owner = db.query(User).filter(User.id == r.from_owner_id).first() if r.from_owner_id else None
        manager = db.query(User).filter(User.id == r.manager_id).first() if r.manager_id else None
        results.append(
            EscalationRead(
                id=r.id,
                ticket_id=r.ticket_id,
                from_owner_id=r.from_owner_id,
                from_owner_name=from_owner.name if from_owner else None,
                manager_id=r.manager_id,
                manager_name=manager.name if manager else None,
                reason_code=r.reason_code,
                note=r.note,
                created_at=r.created_at,
                returned_at=r.returned_at,
            )
        )
    return results
