import json

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError
from opsdesk.backend.app.core.models import Ticket, User

router = APIRouter(prefix="/data")


@router.get("/export")
def export_data(db: Session = Depends(get_db), user: User = Depends(get_current_user), limit: int = Query(5000, ge=1, le=100000)):
    if user.role not in {"lead", "admin", "agent"}:
        raise ForbiddenError("Insufficient permissions to export data")
    rows = db.query(Ticket).limit(limit).all()
    payload = [{
        "id": row.id,
        "ref": row.ref,
        "title": row.title,
        "status": row.status,
        "priority": row.priority,
        "intent": row.intent,
        "region": row.region,
        "queue": row.queue,
        "owner_id": row.owner_id,
        "created_at": row.created_at.isoformat(),
    } for row in rows]
    return JSONResponse(content={"items": payload, "count": len(payload)})
