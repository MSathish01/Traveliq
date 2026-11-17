"""Audit log API router for Phase 7 (OT20/OT21/Section 9).

Constraint: Append-only ledger. NO edit or delete routes exist.
Access restricted to lead and admin roles.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import require_roles
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.models import AuditEvent, User

router = APIRouter(prefix="/audit", tags=["Audit Log"])


@router.get("")
def list_audit_events(
    action: Optional[str] = Query(None, description="Filter by action name"),
    object_type: Optional[str] = Query(None, description="Filter by object type"),
    actor_id: Optional[str] = Query(None, description="Filter by actor user ID"),
    date_from: Optional[datetime] = Query(None, description="Earliest event timestamp"),
    date_to: Optional[datetime] = Query(None, description="Latest event timestamp"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("lead", "admin")),
) -> Dict[str, Any]:
    """
    Returns paginated audit trail events.
    Strictly append-only; edit and delete operations are completely absent.
    """
    query = db.query(AuditEvent)

    if action:
        query = query.filter(AuditEvent.action == action)
    if object_type:
        query = query.filter(AuditEvent.object_type == object_type)
    if actor_id:
        query = query.filter(AuditEvent.actor_id == actor_id)
    if date_from:
        query = query.filter(AuditEvent.created_at >= date_from)
    if date_to:
        query = query.filter(AuditEvent.created_at <= date_to)

    total = query.count()
    events = (
        query.order_by(AuditEvent.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    actor_ids = {e.actor_id for e in events if e.actor_id}
    actors = {u.id: u.name for u in db.query(User).filter(User.id.in_(actor_ids)).all()} if actor_ids else {}

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [
            {
                "id": e.id,
                "actor_id": e.actor_id,
                "actor_name": actors.get(e.actor_id, "System"),
                "action": e.action,
                "object_type": e.object_type,
                "object_id": e.object_id,
                "metadata": e.metadata_json,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in events
        ],
    }
