import re
from typing import Any, Dict, List, Optional, Set
from sqlalchemy.orm import Session

from opsdesk.backend.app.core.models import (
    Agency,
    SideConversation,
    Ticket,
    TicketLink,
    TimelineEvent,
    TransferReview,
    User,
)

STOPWORDS = {
    "the", "a", "an", "in", "on", "at", "for", "to", "of", "and", "or", "is",
    "are", "was", "were", "be", "been", "this", "that", "it", "with", "as",
    "by", "from", "at", "we", "i", "you", "they", "he", "she", "our", "my",
    "your", "their", "please", "kindly", "need", "urgent", "help", "hello",
    "dear", "team", "regards", "thanks", "thank",
}

SYNONYM_CLUSTERS = [
    {"refund", "money", "reimbursement", "compensation", "credit", "payback"},
    {"cancel", "cancellation", "void", "abort", "terminate"},
    {"delay", "delayed", "late", "postponed", "rescheduled"},
    {"hotel", "room", "accommodation", "resort", "property", "stay"},
    {"flight", "airline", "carrier", "plane", "ticket"},
    {"checkin", "check-in", "reception", "desk", "arrival"},
]


def _tokenize(text: str) -> Set[str]:
    words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
    tokens = {w for w in words if w not in STOPWORDS}
    # Expand with canonical cluster representative
    expanded = set(tokens)
    for token in tokens:
        for cluster in SYNONYM_CLUSTERS:
            if token in cluster:
                expanded.update(cluster)
    return expanded


def search_case_memory(
    db: Session,
    ticket: Ticket,
    query: Optional[str] = None,
    min_similarity: float = 0.25,
) -> List[Dict[str, Any]]:
    """
    Phase 8E: Case Memory (OT28).
    Searches historical tickets inside the same agency to find reworded repeats.
    Returns matched tickets with similarity score (0.0 to 1.0) and human-readable reason.
    """
    search_text = query or f"{ticket.title} {ticket.description}"
    query_tokens = _tokenize(search_text)
    if not query_tokens:
        return []

    # Scope strictly to same agency
    historical_tickets = (
        db.query(Ticket)
        .filter(
            Ticket.agency_id == ticket.agency_id,
            Ticket.id != ticket.id,
        )
        .order_by(Ticket.created_at.desc())
        .limit(100)
        .all()
    )

    results = []
    for cand in historical_tickets:
        cand_tokens = _tokenize(f"{cand.title} {cand.description}")
        if not cand_tokens:
            continue

        intersection = query_tokens.intersection(cand_tokens)
        union = query_tokens.union(cand_tokens)

        jaccard = len(intersection) / len(union) if union else 0.0

        # Intent bonus if both tickets share the same intent
        intent_bonus = 0.20 if cand.intent == ticket.intent else 0.0
        # TBOH bonus if exact match
        tboh_bonus = 0.30 if cand.tboh == ticket.tboh else 0.0

        score = round(min(1.0, jaccard * 1.5 + intent_bonus + tboh_bonus), 2)

        if score >= min_similarity:
            shared_words = sorted(list(intersection))[:4]
            reason = (
                f"Shared context: {', '.join(shared_words)} "
                f"({int(score * 100)}% match, intent: '{cand.intent}')"
            )
            results.append({
                "ticket_id": cand.id,
                "ref": cand.ref,
                "title": cand.title,
                "tboh": cand.tboh,
                "intent": cand.intent,
                "status": cand.status,
                "priority": cand.priority,
                "similarity_score": score,
                "reason": reason,
                "created_at": cand.created_at.isoformat(),
            })

    results.sort(key=lambda x: x["similarity_score"], reverse=True)
    return results[:10]


def generate_story_so_far(db: Session, ticket: Ticket) -> Dict[str, Any]:
    """
    Phase 8E: Story So Far Factual Timeline Compiler.
    Strictly constructs verified facts from the DB (cannot hallucinate or invent facts).
    """
    agency = db.query(Agency).filter(Agency.id == ticket.agency_id).first()
    agency_name = agency.name if agency else "Unknown Agency"

    owner = db.query(User).filter(User.id == ticket.owner_id).first() if ticket.owner_id else None
    owner_name = owner.name if owner else "Unassigned (Triage)"

    timeline_rows = (
        db.query(TimelineEvent)
        .filter(TimelineEvent.ticket_id == ticket.id)
        .order_by(TimelineEvent.created_at.asc())
        .all()
    )

    links_count = (
        db.query(TicketLink)
        .filter((TicketLink.ticket_id == ticket.id) | (TicketLink.linked_ticket_id == ticket.id))
        .count()
    )

    conv_count = (
        db.query(SideConversation)
        .filter(SideConversation.ticket_id == ticket.id)
        .count()
    )

    transfers = (
        db.query(TransferReview)
        .filter(TransferReview.ticket_id == ticket.id)
        .order_by(TransferReview.applied_at.asc())
        .all()
    )

    # Compile fact-based chronological narrative steps
    milestones = [
        f"Ticket submitted via {ticket.source} by agency '{agency_name}' under TBOH code '{ticket.tboh}'.",
        f"Initial intent classified as '{ticket.intent}' ({ticket.intent_source}) with '{ticket.priority}' priority.",
    ]

    if ticket.check_in_at:
        milestones.append(f"Guest check-in registered for {ticket.check_in_at.strftime('%Y-%m-%d %H:%M UTC')}.")

    for tr in transfers:
        old_owner = tr.before.get("owner_id", "triage")
        new_owner = tr.after.get("owner_id", "new_owner")
        milestones.append(f"Ticket transferred from '{old_owner}' to '{new_owner}' at {tr.applied_at.strftime('%H:%M')}.")

    if links_count > 0:
        milestones.append(f"Associated with {links_count} linked operational cases in multi-ticket case cluster.")

    if conv_count > 0:
        milestones.append(f"{conv_count} active side conversation threads opened with external/internal partners.")

    milestones.append(f"Current status is '{ticket.status}' owned by '{owner_name}'. Urgency score: {ticket.urgency_score}/100.")

    return {
        "ticket_id": ticket.id,
        "ref": ticket.ref,
        "agency_name": agency_name,
        "tboh": ticket.tboh,
        "current_status": ticket.status,
        "urgency_score": ticket.urgency_score,
        "milestones": milestones,
        "timeline_events_count": len(timeline_rows),
        "linked_cases_count": links_count,
        "side_threads_count": conv_count,
    }
