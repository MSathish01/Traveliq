from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user, require_roles
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.models import Theme, User
from opsdesk.backend.app.insights.schemas import (
    InsightsSummaryResponse,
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
    user: User = Depends(get_current_user),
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
    user: User = Depends(get_current_user),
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
