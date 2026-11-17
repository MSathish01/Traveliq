from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func

from opsdesk.backend.app.core.models import (
    AuditEvent,
    RoutingDecision,
    Ticket,
    TimelineEvent,
    User,
)

# Configurable routing weights (defaults from Section 4.4)
DEFAULT_ROUTING_CONFIG: Dict[str, int] = {
    "region_weight": 40,
    "availability_weight": 25,
    "capacity_weight": 20,
    "skill_weight": 15,
}

current_routing_config: Dict[str, int] = dict(DEFAULT_ROUTING_CONFIG)


def get_routing_config() -> Dict[str, int]:
    return dict(current_routing_config)


def update_routing_config(weights: Dict[str, int]) -> Dict[str, int]:
    for key, val in weights.items():
        if key in current_routing_config:
            current_routing_config[key] = int(val)
    return dict(current_routing_config)


def is_in_shift(agent: User, check_time: datetime | None = None) -> bool:
    """Checks if agent is within their scheduled shift hours."""
    # By default, shifts spanning 00:00 to 23:59 are always active
    if not agent.shift_start or not agent.shift_end:
        return True
    if agent.shift_start == "00:00" and agent.shift_end == "23:59":
        return True
    
    now_str = (check_time or datetime.now(timezone.utc)).strftime("%H:%M")
    if agent.shift_start <= agent.shift_end:
        return agent.shift_start <= now_str <= agent.shift_end
    else:
        # Overnight shift (e.g. 22:00 to 06:00)
        return now_str >= agent.shift_start or now_str <= agent.shift_end


def calculate_agent_load(db: Session, agent_id: str) -> int:
    """Calculates active ticket count currently assigned to agent."""
    active_statuses = ["new", "open", "pending", "escalated"]
    count = (
        db.query(func.count(Ticket.id))
        .filter(Ticket.owner_id == agent_id, Ticket.status.in_(active_statuses))
        .scalar()
    )
    return count or 0


def evaluate_routing(db: Session, ticket: Ticket) -> Tuple[Optional[User], float, str]:
    """
    Evaluates all potential agents for a ticket using the Section 4.4 algorithm.
    Returns: (winning_agent, score, reason_sentence)
    """
    # 1. Eligibility filter
    candidate_agents = (
        db.query(User)
        .filter(
            User.role.in_(["agent", "lead"]),
            User.active.is_(True),
            User.availability.in_(["online", "away"]),
        )
        .all()
    )

    eligible_candidates: List[Tuple[User, int]] = []
    for agent in candidate_agents:
        # Agent must cover ticket's operational region
        if ticket.region and ticket.region not in (agent.regions or []):
            continue
        if not is_in_shift(agent):
            continue
        current_load = calculate_agent_load(db, agent.id)
        capacity = agent.capacity or 6
        if current_load < capacity:
            eligible_candidates.append((agent, current_load))

    if not eligible_candidates:
        reason = "No available agent in region"
        return None, 0.0, reason

    # 2. Score candidates
    cfg = current_routing_config
    scored_candidates = []

    for agent, current_load in eligible_candidates:
        score = 0.0
        reasons_parts = []
        
        # Region match (default 40 pts)
        region_matched = ticket.region in (agent.regions or [])
        if region_matched:
            score += cfg["region_weight"]
            reasons_parts.append(f"region {ticket.region} match")
        else:
            reasons_parts.append(f"cross-region")

        # Availability (default 25 pts online, 15 pts away)
        if agent.availability == "online":
            score += cfg["availability_weight"]
            reasons_parts.append("online")
        elif agent.availability == "away":
            score += round(cfg["availability_weight"] * 0.6, 1)
            reasons_parts.append("away")

        # Free capacity (default 20 pts proportional)
        capacity = agent.capacity or 6
        free_ratio = (capacity - current_load) / capacity
        capacity_score = round(cfg["capacity_weight"] * free_ratio, 1)
        score += capacity_score
        reasons_parts.append(f"load {current_load} of {capacity}")

        # Intent skill match (default 15 pts)
        skill_matched = ticket.intent in (agent.skills or [])
        if skill_matched:
            score += cfg["skill_weight"]
            reasons_parts.append(f"{ticket.intent} skill")

        # Deterministic tie-breaking tuple:
        # (-score, current_load, agent.id)
        tie_key = (-score, current_load, str(agent.id))
        
        reason_sentence = f"Routed to {agent.name}: " + ", ".join(reasons_parts) + "."
        scored_candidates.append((tie_key, agent, score, reason_sentence))

    # Sort deterministically
    scored_candidates.sort(key=lambda x: x[0])
    best = scored_candidates[0]
    winning_agent = best[1]
    best_score = best[2]
    best_reason = best[3]

    return winning_agent, best_score, best_reason


def route_ticket(
    db: Session,
    ticket: Ticket,
    actor_id: Optional[str] = None,
) -> Tuple[Ticket, RoutingDecision]:
    """Executes routing evaluation, updates ticket assignment, records decision and timeline."""
    winning_agent, score, reason = evaluate_routing(db, ticket)

    previous_owner_id = ticket.owner_id
    if winning_agent:
        ticket.owner_id = winning_agent.id
        ticket.queue = "assigned"
        ticket.routing_reason = reason
    else:
        ticket.owner_id = None
        ticket.queue = "triage"
        ticket.routing_reason = reason

    # Record routing decision
    decision = RoutingDecision(
        ticket_id=ticket.id,
        agent_id=winning_agent.id if winning_agent else None,
        score=score,
        reason=reason,
    )
    db.add(decision)

    # Timeline event
    if winning_agent:
        tl_summary = f"Ticket auto-routed to {winning_agent.name} (Score: {score}): {reason}"
        tl_type = "ticket.routed"
    else:
        tl_summary = f"Ticket placed in Triage queue: {reason}"
        tl_type = "ticket.routing_failed"

    tl_event = TimelineEvent(
        ticket_id=ticket.id,
        actor_id=actor_id,
        type=tl_type,
        summary=tl_summary,
        metadata_json={
            "agent_id": winning_agent.id if winning_agent else None,
            "agent_name": winning_agent.name if winning_agent else None,
            "score": score,
            "reason": reason,
            "previous_owner_id": previous_owner_id,
        },
    )
    db.add(tl_event)

    # Audit event
    audit = AuditEvent(
        actor_id=actor_id,
        action="ticket.routed",
        object_type="ticket",
        object_id=ticket.id,
        metadata_json={
            "agent_id": winning_agent.id if winning_agent else None,
            "score": score,
            "reason": reason,
        },
    )
    db.add(audit)

    db.commit()
    db.refresh(ticket)
    db.refresh(decision)
    return ticket, decision


def assign_ticket_owner(
    db: Session,
    ticket: Ticket,
    new_owner_id: Optional[str],
    actor: User,
) -> Ticket:
    """Manually assigns, reassigns, or unassigns ticket owner with timeline & audit logging."""
    previous_owner_id = ticket.owner_id
    previous_owner = db.query(User).filter(User.id == previous_owner_id).first() if previous_owner_id else None
    new_owner = db.query(User).filter(User.id == new_owner_id).first() if new_owner_id else None

    if new_owner_id:
        if not new_owner:
            raise ValueError(f"Agent with id {new_owner_id} does not exist.")
        ticket.owner_id = new_owner.id
        ticket.queue = "assigned"

        if previous_owner_id:
            tl_type = "ticket.reassigned"
            summary = f"Ticket reassigned from {previous_owner.name if previous_owner else previous_owner_id} to {new_owner.name} by {actor.name}."
        else:
            tl_type = "ticket.assigned"
            summary = f"Ticket assigned to {new_owner.name} by {actor.name}."
    else:
        ticket.owner_id = None
        ticket.queue = "triage"
        tl_type = "ticket.unassigned"
        summary = f"Ticket unassigned by {actor.name} and returned to Triage."

    # Record timeline
    tl = TimelineEvent(
        ticket_id=ticket.id,
        actor_id=actor.id,
        type=tl_type,
        summary=summary,
        metadata_json={
            "previous_owner_id": previous_owner_id,
            "new_owner_id": new_owner_id,
            "actor_id": actor.id,
        },
    )
    db.add(tl)

    # Record audit
    audit = AuditEvent(
        actor_id=actor.id,
        action=tl_type,
        object_type="ticket",
        object_id=ticket.id,
        metadata_json={
            "previous_owner_id": previous_owner_id,
            "new_owner_id": new_owner_id,
        },
    )
    db.add(audit)

    db.commit()
    db.refresh(ticket)
    return ticket
