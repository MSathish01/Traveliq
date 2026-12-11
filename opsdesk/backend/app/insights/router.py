from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user, require_roles
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.models import AuditEvent, Ticket, TicketTheme, Theme, User
from opsdesk.backend.app.insights.schemas import (
    BacklogDraftResponse,
    InsightsSummaryResponse,
    SampleTicket,
    ThemeRead,
    ThemeUpdate,
)
from opsdesk.backend.app.insights.service import (
    ensure_default_themes,
    get_insights_summary,
    update_theme_product_link,
)

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("/themes", response_model=InsightsSummaryResponse)
def get_theme_insights(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("agent", "escalation_manager", "lead", "admin")),
):
    """
    Returns weekly insights summary (OT16):
    Top themes this week, comparison with previous week, distinct agencies affected,
    sample tickets, and suggested product or bug links.
    """
    return get_insights_summary(db)


@router.get("/themes/list", response_model=List[ThemeRead])
def list_available_themes(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("agent", "escalation_manager", "lead", "admin")),
):
    """Returns all active themes for tagging dropdowns."""
    ensure_default_themes(db)
    themes = db.query(Theme).order_by(Theme.name.asc()).all()
    return [
        ThemeRead(id=t.id, name=t.name, product_or_bug_link=t.product_or_bug_link)
        for t in themes
    ]


@router.patch("/themes/{theme_id}", response_model=ThemeRead)
def update_theme(
    theme_id: str,
    payload: ThemeUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin")),
):
    """Updates the suggested product or bug link field per theme (OT16)."""
    try:
        theme = update_theme_product_link(db, theme_id, payload.product_or_bug_link)
        return ThemeRead(id=theme.id, name=theme.name, product_or_bug_link=theme.product_or_bug_link)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.post("/themes/{theme_id_or_name}/backlog", response_model=BacklogDraftResponse)
def draft_backlog_item(
    theme_id_or_name: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin")),
):
    """
    Phase 8F: Insight-to-Backlog.
    Drafts an engineering bug or product issue with real ticket evidence and sample tickets.
    """
    normalized = theme_id_or_name.replace("_", " ")
    theme = (
        db.query(Theme)
        .filter((Theme.id == theme_id_or_name) | (Theme.name == theme_id_or_name) | (Theme.name == normalized))
        .first()
    )
    if not theme:
        raise HTTPException(status_code=404, detail="Theme not found.")

    # Find tagged tickets
    from sqlalchemy import select
    ticket_ids_subquery = (
        select(TicketTheme.ticket_id)
        .filter(TicketTheme.theme_id == theme.id)
    )

    tickets = (
        db.query(Ticket)
        .filter(Ticket.id.in_(ticket_ids_subquery))
        .order_by(Ticket.created_at.desc())
        .limit(10)
        .all()
    )

    distinct_agencies = len({t.agency_id for t in tickets})
    sample_tickets = [
        SampleTicket(
            id=t.id,
            ref=t.ref,
            title=t.title,
            tboh=t.tboh,
            priority=t.priority,
            status=t.status,
            created_at=t.created_at.isoformat() if t.created_at else None,
        )
        for t in tickets[:5]
    ]

    title = f"Product Defect / Automation: Recurring '{theme.name}' impact across {distinct_agencies} partner agencies"
    problem_statement = (
        f"Automated root-cause analysis identified {len(tickets)} operational tickets under theme '{theme.name}' "
        f"impacting {distinct_agencies} agencies. Frequent manual handling indicates an integration or partner policy issue."
    )
    suggested_fix = (
        f"Implement automated webhook integration or supplier policy override for '{theme.name}' "
        f"to reduce manual triage load."
    )

    db.add(
        AuditEvent(
            actor_id=user.id,
            action="insights.backlog_drafted",
            object_type="theme",
            object_id=theme.id,
            metadata_json={"theme_name": theme.name, "agencies_affected": distinct_agencies, "ticket_count": len(tickets)},
        )
    )
    db.commit()

    from opsdesk.backend.app.sla.service import get_current_time
    return BacklogDraftResponse(
        title=title,
        theme=theme.name,
        affected_agencies_count=distinct_agencies,
        ticket_count=len(tickets),
        sample_tickets=sample_tickets,
        problem_statement=problem_statement,
        suggested_fix=suggested_fix,
        drafted_at=get_current_time().isoformat(),
    )
