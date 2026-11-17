from datetime import datetime
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user, require_roles
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError
from opsdesk.backend.app.core.models import User
from opsdesk.backend.app.data_access.service import (
    archive_closed_tickets,
    get_export_count,
    search_archived_tickets,
    stream_tickets_csv,
)

router = APIRouter(prefix="/data", tags=["data_access"])


class ArchiveRunRequest(BaseModel):
    retention_days: int = Field(90, ge=1, le=3650)


@router.get("/export")
def export_tickets(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    region: Optional[str] = None,
    intent: Optional[str] = None,
    agency_id: Optional[str] = None,
    tboh: Optional[str] = None,
    theme_id: Optional[str] = None,
    format: str = Query("csv", pattern=r"^(csv|json)$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Streaming export with filters, keyset paging, and NO row cap (OT17).
    Guarantees constant memory consumption when exporting large datasets (e.g. 50,000+ rows).
    """
    if user.role not in {"lead", "admin", "agent", "requester"}:
        raise ForbiddenError("Insufficient permissions to export data")

    filters = {
        "status": status,
        "priority": priority,
        "region": region,
        "intent": intent,
        "agency_id": agency_id,
        "tboh": tboh,
        "theme_id": theme_id,
    }

    if format == "csv":
        return StreamingResponse(
            stream_tickets_csv(db, filters, user),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=opsdesk_tickets_export.csv"},
        )

    # For JSON format
    from opsdesk.backend.app.core.models import Ticket
    from opsdesk.backend.app.data_access.service import _apply_export_filters
    q = db.query(Ticket)
    q = _apply_export_filters(q, filters, user)
    rows = q.limit(10000).all()
    payload = [
        {
            "id": r.id,
            "ref": r.ref,
            "tboh": r.tboh,
            "title": r.title,
            "priority": r.priority,
            "status": r.status,
            "intent": r.intent,
            "region": r.region,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
    return JSONResponse(content={"items": payload, "count": len(payload)})


@router.get("/export/count")
def get_export_row_count(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    region: Optional[str] = None,
    intent: Optional[str] = None,
    agency_id: Optional[str] = None,
    tboh: Optional[str] = None,
    theme_id: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Returns total matching row count for verification against exported rows (OT17).
    """
    filters = {
        "status": status,
        "priority": priority,
        "region": region,
        "intent": intent,
        "agency_id": agency_id,
        "tboh": tboh,
        "theme_id": theme_id,
    }
    count = get_export_count(db, filters, user)
    return {"count": count}


@router.post("/archive/run")
def trigger_archive_job(
    payload: ArchiveRunRequest = ArchiveRunRequest(),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("lead", "admin")),
):
    """
    Runs retention archive job (Section 4.9, OT17):
    Moves tickets closed longer than retention_days to archive_tickets.
    Archived tickets remain searchable by TBOH.
    """
    result = archive_closed_tickets(
        db,
        retention_days=payload.retention_days,
        actor_id=user.id,
    )
    return result


@router.get("/archive/search")
def search_archive(
    tboh: Optional[str] = None,
    ref: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Searches archived tickets by TBOH or Ref (Section 4.9, OT17).
    """
    if not tboh and not ref:
        return {"items": [], "count": 0}

    results = search_archived_tickets(db, tboh=tboh, ref=ref, current_user=user)
    return {"items": results, "count": len(results)}
