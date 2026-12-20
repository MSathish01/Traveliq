import math
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import func
from sqlalchemy.orm import Session

from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    Escalation,
    RegionCalendar,
    RoutingDecision,
    SlaState,
    Ticket,
    TimelineEvent,
    User,
)

# Base resolution windows in minutes (Section 4.6)
BASE_SLA_MINUTES = {
    "urgent": 240,     # 4 hours
    "high": 480,       # 8 hours
    "normal": 1440,    # 24 hours
    "low": 2880,       # 48 hours
}

# In-memory simulation clock offset in minutes
_SIMULATION_OFFSET_MINUTES: int = 0


def get_simulation_offset() -> int:
    global _SIMULATION_OFFSET_MINUTES
    return _SIMULATION_OFFSET_MINUTES


def set_simulation_offset(minutes: int) -> int:
    global _SIMULATION_OFFSET_MINUTES
    _SIMULATION_OFFSET_MINUTES = minutes
    return _SIMULATION_OFFSET_MINUTES


def advance_simulation_clock(minutes: int) -> int:
    global _SIMULATION_OFFSET_MINUTES
    _SIMULATION_OFFSET_MINUTES += minutes
    return _SIMULATION_OFFSET_MINUTES


def reset_simulation_clock() -> None:
    global _SIMULATION_OFFSET_MINUTES
    _SIMULATION_OFFSET_MINUTES = 0


def get_current_time() -> datetime:
    """Returns current simulated UTC time without timezone info (for SQLite consistency)."""
    base = datetime.now(timezone.utc).replace(tzinfo=None)
    offset = get_simulation_offset()
    if offset != 0:
        base += timedelta(minutes=offset)
    return base


def calculate_sla_window(
    db: Session,
    ticket: Ticket,
    start_at: Optional[datetime] = None,
) -> Tuple[int, datetime, float]:
    """
    Computes SLA resolution window with check-in/LCD multipliers and holiday skipping.
    Returns: (window_minutes, due_at, multiplier)
    """
    start = start_at or ticket.created_at or get_current_time()
    base_minutes = BASE_SLA_MINUTES.get(ticket.priority.lower(), 1440)

    # Calculate trip proximity multiplier (Section 4.6)
    proximity_dates = [d for d in [ticket.check_in_at, ticket.lcd_at] if d is not None]
    multiplier = 1.0

    if proximity_dates:
        earliest_target = min(proximity_dates)
        # Distance from start to earliest trip event in minutes
        delta_seconds = (earliest_target - start).total_seconds()
        delta_hours = delta_seconds / 3600.0

        if delta_hours < 24:
            multiplier = 0.25
        elif delta_hours < 72:
            multiplier = 0.50
        elif delta_hours < 168:  # 7 days
            multiplier = 0.75
        else:
            multiplier = 1.0

    effective_minutes = max(int(base_minutes * multiplier), 30)

    # Initial tentative due date
    due_at = start + timedelta(minutes=effective_minutes)

    # Skip regional holidays from region_calendar (Section 4.6)
    if ticket.region and ticket.region != "unknown":
        holidays = (
            db.query(RegionCalendar)
            .filter(RegionCalendar.region == ticket.region)
            .all()
        )
        holiday_days_added = 0
        for h in holidays:
            try:
                h_date = datetime.strptime(h.date_value, "%Y-%m-%d").date()
                # If holiday date falls between start date and due_at date
                if start.date() <= h_date <= due_at.date():
                    holiday_days_added += 1
            except ValueError:
                continue

        if holiday_days_added > 0:
            due_at += timedelta(days=holiday_days_added)
            effective_minutes += holiday_days_added * 1440

    return effective_minutes, due_at, multiplier


def compute_sla_state(
    ticket: Ticket,
    window_minutes: int,
    start_at: datetime,
    due_at: datetime,
    now: Optional[datetime] = None,
) -> Tuple[str, float]:
    """
    Calculates SLA state:
    - on_track: < 75% window consumed
    - at_risk: >= 75% and < 100% window consumed
    - breached: >= 100% window consumed (or escalated / closed past due)
    Returns (state, percent_consumed)
    """
    current_time = now or get_current_time()

    # Closed or resolved tickets
    if ticket.status in {"closed", "resolved"}:
        closed_time = ticket.closed_at or ticket.updated_at or current_time
        if closed_time > due_at:
            return "breached", 100.0
        return "on_track", 0.0

    total_window_seconds = max((due_at - start_at).total_seconds(), 60.0)
    elapsed_seconds = (current_time - start_at).total_seconds()

    if elapsed_seconds <= 0:
        percent = 0.0
    else:
        percent = round((elapsed_seconds / total_window_seconds) * 100.0, 1)

    if percent >= 100.0:
        state = "breached"
    elif percent >= 75.0:
        state = "at_risk"
    else:
        state = "on_track"

    return state, percent


TYPICAL_HANDLING_MINUTES: Dict[str, int] = {
    "refund": 20,
    "cancellation": 15,
    "amendment": 15,
    "voucher_confirmation": 10,
    "payment_issue": 20,
    "inventory_sync": 15,
    "supplier_issue": 25,
    "check_in_issue": 10,
    "special_request": 10,
    "other": 15,
}


def get_next_deadline_info(
    ticket: Ticket,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    Calculate next deadline (earliest of check-in, LCD, or departure).
    Returns deadline type, datetime, and hours until deadline.
    
    Used for T1 requirement: "Next deadline: LCD in 5h" display.
    """
    current_time = now or get_current_time()
    
    deadlines = []
    if ticket.check_in_at and ticket.check_in_at > current_time:
        deadlines.append(("check_in", ticket.check_in_at))
    if ticket.lcd_at and ticket.lcd_at > current_time:
        deadlines.append(("lcd", ticket.lcd_at))
    # Note: departure field not in current model, but keep logic for future
    
    if not deadlines:
        # All dates are in the past or not set
        return {
            "has_deadline": False,
            "deadline_type": None,
            "deadline_at": None,
            "hours_until": 0,
            "display_text": "No upcoming deadline"
        }
    
    # Get earliest deadline
    deadline_type, deadline_at = min(deadlines, key=lambda x: x[1])
    hours_until = round((deadline_at - current_time).total_seconds() / 3600.0, 1)
    
    # Format display text
    deadline_labels = {
        "check_in": "Check-in",
        "lcd": "LCD",
        "departure": "Departure"
    }
    label = deadline_labels.get(deadline_type, deadline_type.replace("_", " ").title())
    
    if hours_until < 1:
        time_text = f"{int(hours_until * 60)}m"
    elif hours_until < 24:
        time_text = f"{hours_until:.1f}h"
    elif hours_until < 168:  # < 7 days
        days = hours_until / 24
        time_text = f"{days:.1f} days"
    else:
        days = int(hours_until / 24)
        time_text = f"{days} days"
    
    return {
        "has_deadline": True,
        "deadline_type": deadline_type,
        "deadline_at": deadline_at.isoformat(),
        "hours_until": hours_until,
        "display_text": f"{label} in {time_text}"
    }


def compute_trip_clock_urgency(
    db: Session,
    ticket: Ticket,
    percent_sla_consumed: float,
    now: Optional[datetime] = None,
) -> Tuple[int, Dict[str, Any]]:
    """
    Computes Urgency score (0 to 100) and breakdown based on:
    1. Priority (max 35 pts): urgent=35, high=25, normal=15, low=5
    2. Proximity to check-in or LCD (max 35 pts):
       - <= 12 hours: 35
       - <= 24 hours: 25
       - <= 48 hours: 15
       - > 48 hours: 5
       - Neither date: 5
    3. Share of SLA used (max 20 pts):
       - >= 75%: 20
       - >= 50%: 10
       - < 50%: 0
    4. Agency Tier (max 10 pts):
       - platinum: 10
       - gold: 5
       - standard: 0
    Capped at 100.
    """
    current_time = now or get_current_time()

    # 1. Priority points
    priority_map = {"urgent": 35, "high": 25, "normal": 15, "low": 5}
    priority_pts = priority_map.get(ticket.priority, 15)

    # 2. Trip-clock proximity points
    trip_clock_pts = 5
    hours_to_checkin: Optional[float] = None
    hours_to_lcd: Optional[float] = None

    if ticket.check_in_at:
        hours_to_checkin = round((ticket.check_in_at - current_time).total_seconds() / 3600.0, 1)
    if ticket.lcd_at:
        hours_to_lcd = round((ticket.lcd_at - current_time).total_seconds() / 3600.0, 1)

    effective_hours: Optional[float] = None
    if hours_to_checkin is not None and hours_to_lcd is not None:
        effective_hours = min(hours_to_checkin, hours_to_lcd)
    elif hours_to_checkin is not None:
        effective_hours = hours_to_checkin
    elif hours_to_lcd is not None:
        effective_hours = hours_to_lcd

    if effective_hours is not None:
        if effective_hours <= 12.0:
            trip_clock_pts = 35
        elif effective_hours <= 24.0:
            trip_clock_pts = 25
        elif effective_hours <= 48.0:
            trip_clock_pts = 15
        else:
            trip_clock_pts = 5

    # 3. Share of SLA used points
    if percent_sla_consumed >= 75.0:
        sla_share_pts = 20
    elif percent_sla_consumed >= 50.0:
        sla_share_pts = 10
    else:
        sla_share_pts = 0

    # 4. Agency tier points
    agency_tier_pts = 0
    if ticket.agency_id:
        agency = db.query(Agency).filter(Agency.id == ticket.agency_id).first()
        if agency:
            tier_lower = (agency.tier or "").lower()
            if "platinum" in tier_lower:
                agency_tier_pts = 10
            elif "gold" in tier_lower:
                agency_tier_pts = 5

    total = min(100, max(0, priority_pts + trip_clock_pts + sla_share_pts + agency_tier_pts))

    breakdown = {
        "priority_pts": priority_pts,
        "trip_clock_pts": trip_clock_pts,
        "sla_share_pts": sla_share_pts,
        "agency_tier_pts": agency_tier_pts,
        "total": total,
        "hours_to_checkin": hours_to_checkin,
        "hours_to_lcd": hours_to_lcd,
        "sla_elapsed_percent": percent_sla_consumed,
    }
    return total, breakdown


def compute_save_window(
    db: Session,
    ticket: Ticket,
    due_at: datetime,
    now: Optional[datetime] = None,
) -> Tuple[bool, Optional[int], str]:
    """
    Evaluates whether ticket is inside the Save Window:
    Estimates handling time from queue backlog ahead of this ticket.
    If estimated completion time exceeds due_at or remaining window <= backlog handling time:
    returns (is_active, minutes_to_breach, warning_message).
    """
    current_time = now or get_current_time()

    if ticket.status in {"closed", "resolved"}:
        return False, None, "Ticket resolved"

    # Estimate backlog handling time
    own_handling_time = TYPICAL_HANDLING_MINUTES.get(ticket.intent, 15)

    if ticket.owner_id:
        # Check tickets ahead of this ticket in agent's active queue
        agent_tickets = (
            db.query(Ticket)
            .filter(
                Ticket.owner_id == ticket.owner_id,
                Ticket.status.in_(["new", "open", "pending", "escalated"]),
                Ticket.id != ticket.id,
            )
            .all()
        )
        backlog_minutes = sum(
            TYPICAL_HANDLING_MINUTES.get(t.intent, 15) for t in agent_tickets
        ) + own_handling_time
    else:
        # Triage backlog approximation: average 2 preceding triage tickets
        triage_ahead = (
            db.query(Ticket)
            .filter(
                Ticket.owner_id.is_(None),
                Ticket.status.in_(["new", "open", "pending", "escalated"]),
                Ticket.created_at < ticket.created_at,
            )
            .count()
        )
        backlog_minutes = (min(triage_ahead, 5) * 15) + own_handling_time

    estimated_finish = current_time + timedelta(minutes=backlog_minutes)
    remaining_window_minutes = int((due_at - current_time).total_seconds() / 60)

    if estimated_finish > due_at or remaining_window_minutes <= backlog_minutes:
        breach_mins = max(0, remaining_window_minutes)
        msg = (
            f"Save Window Alert: Backlog handling estimate ({backlog_minutes}m) "
            f"exceeds available SLA time ({remaining_window_minutes}m). Will breach in {breach_mins}m."
        )
        return True, breach_mins, msg

    return False, None, "Within safe handling window"


def update_ticket_sla(db: Session, ticket: Ticket) -> SlaState:
    """Computes, persists and updates SLA state, Trip-Clock urgency, and Save Window for a single ticket."""
    now = get_current_time()
    start_at = ticket.created_at or now

    window_minutes, due_at, _ = calculate_sla_window(db, ticket, start_at)
    state, percent = compute_sla_state(ticket, window_minutes, start_at, due_at, now)

    # Sync due_at onto ticket model
    ticket.due_at = due_at

    # Phase 8A: Compute trip-clock urgency score & breakdown
    urgency, breakdown = compute_trip_clock_urgency(db, ticket, percent, now)
    ticket.urgency_score = urgency
    ticket.urgency_breakdown = breakdown

    # Phase 8A: Compute Save Window estimate
    save_active, breach_mins, _ = compute_save_window(db, ticket, due_at, now)
    ticket.save_window_active = save_active
    ticket.save_window_breach_minutes = breach_mins

    sla_record = db.query(SlaState).filter(SlaState.ticket_id == ticket.id).first()
    if sla_record is None:
        sla_record = SlaState(
            ticket_id=ticket.id,
            window_minutes=window_minutes,
            start_at=start_at,
            due_at=due_at,
            state=state,
            urgency_score=urgency,
            updated_at=now,
        )
        db.add(sla_record)
    else:
        sla_record.window_minutes = window_minutes
        sla_record.due_at = due_at
        sla_record.state = state
        sla_record.urgency_score = urgency
        sla_record.updated_at = now

    db.commit()
    db.refresh(sla_record)
    return sla_record


def recalculate_all_open_slas(db: Session) -> List[Dict]:
    """Recalculates SLA state for all active tickets in the system."""
    active_tickets = (
        db.query(Ticket)
        .filter(Ticket.status.in_(["new", "open", "pending", "escalated"]))
        .all()
    )
    results = []
    for t in active_tickets:
        record = update_ticket_sla(db, t)
        results.append({
            "ticket_id": t.id,
            "ref": t.ref,
            "priority": t.priority,
            "status": t.status,
            "state": record.state,
            "urgency_score": record.urgency_score,
            "due_at": record.due_at.isoformat(),
        })
    return results


def find_eligible_manager(db: Session, region: Optional[str] = None) -> Optional[User]:
    """Finds an Escalation Manager or Lead covering the region with fewest active escalations."""
    managers = (
        db.query(User)
        .filter(
            User.role.in_(["escalation_manager", "lead", "admin"]),
            User.active.is_(True),
        )
        .all()
    )
    if not managers:
        return None

    # Filter by region if possible
    candidates = []
    for m in managers:
        m_regions = m.regions or []
        if "All" in m_regions or not region or region in m_regions:
            candidates.append(m)

    if not candidates:
        candidates = managers  # Fallback to any active manager

    # Count open escalations per manager
    escalation_counts = (
        db.query(Ticket.owner_id, func.count(Ticket.id))
        .filter(Ticket.status == "escalated", Ticket.owner_id.isnot(None))
        .group_by(Ticket.owner_id)
        .all()
    )
    counts_map = dict(escalation_counts)

    # Sort deterministically by (open_escalations, user.id)
    candidates.sort(key=lambda u: (counts_map.get(u.id, 0), str(u.id)))
    return candidates[0]


def escalate_ticket_operation(
    db: Session,
    ticket: Ticket,
    reason_code: str,
    note: str,
    manager_id: Optional[str],
    actor: User,
) -> Tuple[Ticket, Escalation]:
    """
    Executes escalation: status -> escalated, queue -> escalation,
    owner -> manager, creates Escalation record, writes timeline event and audit.
    """
    if not reason_code or not reason_code.strip():
        raise ValueError("Reason code is required to escalate a ticket.")
    if not note or not note.strip():
        raise ValueError("An explanatory note is required to escalate a ticket.")

    # Find manager
    assigned_manager: Optional[User] = None
    if manager_id:
        assigned_manager = db.query(User).filter(User.id == manager_id).first()
        if not assigned_manager:
            raise ValueError(f"Manager with ID '{manager_id}' not found.")
    else:
        assigned_manager = find_eligible_manager(db, ticket.region)

    if not assigned_manager:
        raise ValueError("No eligible Escalation Manager found for this region.")

    previous_owner_id = ticket.owner_id
    previous_owner = db.query(User).filter(User.id == previous_owner_id).first() if previous_owner_id else None
    previous_owner_name = previous_owner.name if previous_owner else "Unassigned"

    # Update ticket
    ticket.status = "escalated"
    ticket.queue = "escalation"
    ticket.owner_id = assigned_manager.id

    now = get_current_time()

    # Record escalation entity
    escalation = Escalation(
        ticket_id=ticket.id,
        from_owner_id=previous_owner_id,
        manager_id=assigned_manager.id,
        reason_code=reason_code.strip().upper(),
        note=note.strip(),
        created_at=now,
    )
    db.add(escalation)

    # Update SLA state
    update_ticket_sla(db, ticket)

    # Activity timeline event
    tl = TimelineEvent(
        ticket_id=ticket.id,
        actor_id=actor.id,
        type="ticket.escalated",
        summary=f"Ticket escalated to {assigned_manager.name} ({reason_code.upper()}): {note.strip()}",
        metadata_json={
            "reason_code": reason_code.upper(),
            "note": note.strip(),
            "previous_owner_id": previous_owner_id,
            "previous_owner_name": previous_owner_name,
            "manager_id": assigned_manager.id,
            "manager_name": assigned_manager.name,
        },
    )
    db.add(tl)

    # Audit event
    audit = AuditEvent(
        actor_id=actor.id,
        action="ticket.escalate",
        object_type="ticket",
        object_id=ticket.id,
        metadata_json={
            "reason_code": reason_code.upper(),
            "manager_id": assigned_manager.id,
            "previous_owner_id": previous_owner_id,
        },
    )
    db.add(audit)

    db.commit()
    db.refresh(ticket)
    db.refresh(escalation)
    return ticket, escalation


def return_ticket_from_escalation(
    db: Session,
    ticket: Ticket,
    note: Optional[str],
    actor: User,
) -> Ticket:
    """Returns ticket from Escalation queue back to Operations (OT14)."""
    if ticket.status != "escalated":
        raise ValueError("Only tickets currently in 'escalated' status can be returned to operations.")

    # Find the most recent active escalation record
    esc = (
        db.query(Escalation)
        .filter(Escalation.ticket_id == ticket.id, Escalation.returned_at.is_(None))
        .order_by(Escalation.created_at.desc())
        .first()
    )

    now = get_current_time()
    if esc:
        esc.returned_at = now

    # Restore previous owner or assign to triage
    restored_owner_id = esc.from_owner_id if esc and esc.from_owner_id else None
    restored_owner = db.query(User).filter(User.id == restored_owner_id).first() if restored_owner_id else None

    ticket.status = "open"
    if restored_owner:
        ticket.owner_id = restored_owner.id
        ticket.queue = "assigned"
        owner_name = restored_owner.name
    else:
        ticket.owner_id = None
        ticket.queue = "triage"
        owner_name = "Triage (Unassigned)"

    # Recalculate SLA
    update_ticket_sla(db, ticket)

    summary = f"Ticket returned from Escalation to operations ({owner_name}) by {actor.name}."
    if note and note.strip():
        summary += f" Note: {note.strip()}"

    tl = TimelineEvent(
        ticket_id=ticket.id,
        actor_id=actor.id,
        type="ticket.escalation_returned",
        summary=summary,
        metadata_json={
            "returned_by_id": actor.id,
            "restored_owner_id": restored_owner_id,
            "note": note,
        },
    )
    db.add(tl)

    audit = AuditEvent(
        actor_id=actor.id,
        action="ticket.escalation_returned",
        object_type="ticket",
        object_id=ticket.id,
        metadata_json={"restored_owner_id": restored_owner_id},
    )
    db.add(audit)

    db.commit()
    db.refresh(ticket)
    return ticket
