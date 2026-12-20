"""
T9: Archival & Retention Router

Admin-only endpoints for managing ticket archival.
All endpoints require admin role.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError
from opsdesk.backend.app.core.models import AuditEvent, Ticket, User, utcnow
from opsdesk.backend.app.archival.service import (
    archive_old_closed_tickets,
    get_archive_statistics,
    search_archived_tickets,
)
from opsdesk.backend.app.core.config import settings

router = APIRouter(prefix="/archive", tags=["Archival"])

ADMIN_ROLES = {"admin", "lead"}


def _require_admin(user: User) -> User:
    if user.role not in ADMIN_ROLES:
        raise ForbiddenError("Admin or lead role required for archival operations")
    return user


@router.post("/run")
def run_archive(
    days: Optional[int] = Query(
        None,
        ge=1,
        description="Archive tickets closed more than N days ago. Defaults to ARCHIVE_RETENTION_DAYS config."
    ),
    dry_run: bool = Query(
        False,
        description="Preview what would be archived without making changes"
    ),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    T9: Run the archival job.

    Marks closed tickets older than the threshold as archived so they
    leave hot queues. Archived tickets remain searchable and exportable.

    - Requires: admin or lead role
    - Default threshold: ARCHIVE_RETENTION_DAYS from config (90 days)
    - Nothing is deleted — only flagged as archived
    - Creates an audit entry when tickets are archived (not in dry-run)
    """
    _require_admin(user)

    result = archive_old_closed_tickets(
        db,
        days_threshold=days,
        dry_run=dry_run,
    )

    # Persist audit entry for real (non-dry-run) runs
    if not dry_run and result["archived_count"] > 0:
        db.add(AuditEvent(
            actor_id=user.id,
            action="archive.run",
            object_type="tickets",
            object_id=None,
            metadata_json={
                "archived_count": result["archived_count"],
                "threshold_days": result["threshold_days"],
                "cutoff_date": result["cutoff_date"],
                "ticket_refs_sample": result["ticket_refs"][:20],
            },
        ))
        db.commit()

    return {
        **result,
        "message": (
            f"Dry run: {result['archived_count']} ticket(s) would be archived."
            if dry_run
            else f"{result['archived_count']} ticket(s) archived successfully."
        ),
    }


@router.get("/stats")
def get_stats(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    T9: Get archival statistics.

    Returns count, date range, and status breakdown of archived tickets.
    Requires: admin or lead role.
    """
    _require_admin(user)
    return get_archive_statistics(db)


@router.get("/search")
def search_archive(
    q: str = Query(..., min_length=1, description="Search by TBOH, ref, or title"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    T9: Search archived tickets.

    Archived tickets are searchable by TBOH and ticket reference for staff.
    - Requires: admin or lead role
    - Returns: list of matching archived tickets
    """
    _require_admin(user)
    tickets = search_archived_tickets(db, query=q, limit=limit)

    return [
        {
            "id": t.id,
            "ref": t.ref,
            "tboh": t.tboh,
            "title": t.title,
            "status": t.status,
            "priority": t.priority,
            "intent": t.intent,
            "region": t.region,
            "closed_at": t.closed_at.isoformat() if t.closed_at else None,
            "archived_at": t.archived_at.isoformat() if t.archived_at else None,
        }
        for t in tickets
    ]


@router.get("/config")
def get_archive_config(
    user: User = Depends(get_current_user),
):
    """
    T9: Return current archival configuration.

    Shows the configured retention threshold so the UI can display it.
    Requires: admin or lead role.
    """
    _require_admin(user)
    return {
        "archive_after_days": settings.ARCHIVE_RETENTION_DAYS,
        "description": (
            f"Closed tickets older than {settings.ARCHIVE_RETENTION_DAYS} days "
            "are eligible for archival."
        ),
    }
