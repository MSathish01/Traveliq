from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.models import Ticket, User

router = APIRouter(prefix="/insights")


@router.get("/themes")
def get_themes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    tickets = db.query(Ticket).all()
    counts = Counter(ticket.intent for ticket in tickets)
    return {"themes": [{"name": name, "count": count} for name, count in sorted(counts.items())], "total_tickets": len(tickets)}
