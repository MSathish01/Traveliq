import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
from sqlalchemy import func
from sqlalchemy.orm import Session

from opsdesk.backend.app.core.models import Agency, Theme, Ticket, TicketTheme
from opsdesk.backend.app.sla.service import get_current_time

FIXED_THEMES = [
    "refund delay",
    "inventory sync",
    "special request",
    "payment failure",
    "voucher issue",
    "cancellation policy",
    "supplier no response",
    "other",
]

# Rule keywords for automated theme tagging
THEME_RULES = {
    "refund delay": [
        r"\brefund\b",
        r"\bdelay\b",
        r"\bdelayed refund\b",
        r"\bchargeback\b",
        r"\breimbursement\b",
        r"\bmoney back\b",
    ],
    "inventory sync": [
        r"\binventory\b",
        r"\bsync\b",
        r"\boverbooking\b",
        r"\brate parity\b",
        r"\bsold out\b",
        r"\bavailability\b",
        r"\brate mismatch\b",
    ],
    "special request": [
        r"\bspecial request\b",
        r"\bhoneymoon\b",
        r"\bhigh floor\b",
        r"\baccessible\b",
        r"\bwheelchair\b",
        r"\bcrib\b",
        r"\bdietary\b",
        r"\blate check-in\b",
        r"\bearly check-in\b",
    ],
    "payment failure": [
        r"\bpayment\b",
        r"\bcard\b",
        r"\bdeclined?\b",
        r"\bfailed transaction\b",
        r"\bgateway\b",
        r"\bbilling\b",
        r"\binvoice\b",
        r"\botp\b",
    ],
    "voucher issue": [
        r"\bvoucher\b",
        r"\bconfirmation number\b",
        r"\be-voucher\b",
        r"\bmissing voucher\b",
        r"\bbooking id\b",
    ],
    "cancellation policy": [
        r"\bcancell?ation\b",
        r"\bcancel\b",
        r"\bpenalty\b",
        r"\bnon-refundable\b",
        r"\bfree cancellation\b",
        r"\bpolicy\b",
        r"\bcutoff\b",
    ],
    "supplier no response": [
        r"\bsupplier\b",
        r"\bno response\b",
        r"\bsilent\b",
        r"\bunresponsive\b",
        r"\bpartner delayed\b",
        r"\bhotel not responding\b",
        r"\bvendor\b",
    ],
}


def ensure_default_themes(db: Session) -> Dict[str, Theme]:
    """Ensures the 8 fixed themes exist in the database."""
    theme_map: Dict[str, Theme] = {}
    for name in FIXED_THEMES:
        t = db.query(Theme).filter(Theme.name == name).first()
        if not t:
            t = Theme(name=name)
            db.add(t)
            db.flush()
        theme_map[name] = t
    db.commit()
    return theme_map


def classify_themes_for_ticket(title: str, description: str, intent: str) -> List[str]:
    """Evaluates rules against title, description, and intent to deduce themes."""
    text = f"{title} {description}".lower()
    matched: Set[str] = set()

    # Intent shortcut checks
    intent_norm = (intent or "").lower()
    if "refund" in intent_norm:
        matched.add("refund delay")
    if "inventory" in intent_norm:
        matched.add("inventory sync")
    if "special_request" in intent_norm:
        matched.add("special request")
    if "payment" in intent_norm:
        matched.add("payment failure")
    if "voucher" in intent_norm:
        matched.add("voucher issue")
    if "cancellation" in intent_norm:
        matched.add("cancellation policy")
    if "supplier" in intent_norm:
        matched.add("supplier no response")

    # Keyword regex scanning
    for theme_name, patterns in THEME_RULES.items():
        for pat in patterns:
            if re.search(pat, text):
                matched.add(theme_name)
                break

    if not matched:
        matched.add("other")

    return sorted(list(matched))


def auto_tag_ticket_themes(db: Session, ticket: Ticket) -> List[Theme]:
    """Tags ticket automatically upon creation using rule-based classification."""
    theme_names = classify_themes_for_ticket(ticket.title, ticket.description, ticket.intent)
    theme_map = ensure_default_themes(db)

    applied_themes = []
    for name in theme_names:
        theme = theme_map.get(name)
        if not theme:
            continue
        # Avoid duplicate link
        existing = (
            db.query(TicketTheme)
            .filter(TicketTheme.ticket_id == ticket.id, TicketTheme.theme_id == theme.id)
            .first()
        )
        if not existing:
            tt = TicketTheme(ticket_id=ticket.id, theme_id=theme.id)
            db.add(tt)
            applied_themes.append(theme)
        else:
            applied_themes.append(theme)
    db.commit()
    return applied_themes


def tag_ticket(db: Session, ticket_id: str, theme_name: str) -> TicketTheme:
    """Explicitly tags a ticket with a theme by agent."""
    theme_name_clean = theme_name.strip().lower()
    theme = db.query(Theme).filter(Theme.name == theme_name_clean).first()
    if not theme:
        theme = Theme(name=theme_name_clean)
        db.add(theme)
        db.flush()

    existing = (
        db.query(TicketTheme)
        .filter(TicketTheme.ticket_id == ticket_id, TicketTheme.theme_id == theme.id)
        .first()
    )
    if existing:
        return existing

    tt = TicketTheme(ticket_id=ticket_id, theme_id=theme.id)
    db.add(tt)
    db.commit()
    db.refresh(tt)
    return tt


def untag_ticket(db: Session, ticket_id: str, theme_id: str) -> bool:
    """Removes a theme tag from a ticket."""
    tt = (
        db.query(TicketTheme)
        .filter(TicketTheme.ticket_id == ticket_id, TicketTheme.theme_id == theme_id)
        .first()
    )
    if not tt:
        return False
    db.delete(tt)
    db.commit()
    return True


def get_ticket_themes(db: Session, ticket_id: str) -> List[Theme]:
    """Returns all themes associated with a ticket."""
    return (
        db.query(Theme)
        .join(TicketTheme, TicketTheme.theme_id == Theme.id)
        .filter(TicketTheme.ticket_id == ticket_id)
        .all()
    )


def update_theme_product_link(db: Session, theme_id: str, link: Optional[str]) -> Theme:
    """Updates the suggested product or bug link field per theme (OT16)."""
    theme = db.query(Theme).filter(Theme.id == theme_id).first()
    if not theme:
        raise ValueError(f"Theme {theme_id} not found")
    theme.product_or_bug_link = link
    db.commit()
    db.refresh(theme)
    return theme


def get_insights_summary(db: Session, now: Optional[datetime] = None) -> Dict:
    """
    Computes top themes this week, comparison with last week, affected agencies,
    and sample tickets (OT16).
    """
    current_time = now or get_current_time()
    one_week_ago = current_time - timedelta(days=7)
    two_weeks_ago = current_time - timedelta(days=14)

    ensure_default_themes(db)
    all_themes = db.query(Theme).order_by(Theme.name.asc()).all()

    theme_stats = []
    total_this_week = 0
    total_last_week = 0

    for theme in all_themes:
        # Tickets tagged with this theme
        tagged_records = (
            db.query(TicketTheme, Ticket)
            .join(Ticket, Ticket.id == TicketTheme.ticket_id)
            .filter(TicketTheme.theme_id == theme.id)
            .all()
        )

        this_week_tickets = []
        last_week_tickets = []
        agencies_affected_set: Set[str] = set()

        for tt, ticket in tagged_records:
            t_time = ticket.created_at or tt.created_at
            if t_time >= one_week_ago and t_time <= current_time:
                this_week_tickets.append(ticket)
                if ticket.agency_id:
                    agencies_affected_set.add(ticket.agency_id)
            elif t_time >= two_weeks_ago and t_time < one_week_ago:
                last_week_tickets.append(ticket)

        count_this_week = len(this_week_tickets)
        count_last_week = len(last_week_tickets)

        total_this_week += count_this_week
        total_last_week += count_last_week

        # Percent change
        if count_last_week == 0:
            percent_change = 100.0 if count_this_week > 0 else 0.0
        else:
            percent_change = round(((count_this_week - count_last_week) / count_last_week) * 100.0, 1)

        # Sample tickets (up to 3 most recent)
        this_week_tickets.sort(key=lambda x: x.created_at or current_time, reverse=True)
        sample_tickets = [
            {
                "id": t.id,
                "ref": t.ref,
                "title": t.title,
                "tboh": t.tboh,
                "priority": t.priority,
                "status": t.status,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in this_week_tickets[:3]
        ]

        # If no tickets this week, provide any recent sample
        if not sample_tickets and tagged_records:
            recent_all = [t for _, t in tagged_records]
            recent_all.sort(key=lambda x: x.created_at or current_time, reverse=True)
            sample_tickets = [
                {
                    "id": t.id,
                    "ref": t.ref,
                    "title": t.title,
                    "tboh": t.tboh,
                    "priority": t.priority,
                    "status": t.status,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
                for t in recent_all[:3]
            ]

        theme_stats.append({
            "id": theme.id,
            "name": theme.name,
            "count_this_week": count_this_week,
            "count_last_week": count_last_week,
            "percent_change": percent_change,
            "distinct_agencies_affected": len(agencies_affected_set),
            "product_or_bug_link": theme.product_or_bug_link,
            "sample_tickets": sample_tickets,
        })

    # Sort themes by count this week descending
    theme_stats.sort(key=lambda x: (x["count_this_week"], x["count_last_week"]), reverse=True)

    return {
        "themes": theme_stats,
        "total_tickets_this_week": total_this_week,
        "total_tickets_last_week": total_last_week,
        "window_start": one_week_ago.isoformat(),
        "window_end": current_time.isoformat(),
    }
