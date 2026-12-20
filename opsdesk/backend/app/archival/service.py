"""
T9: Archival & Retention Service

Handles archiving of old closed tickets to keep hot queues fast.
Archived tickets remain searchable and exportable but don't appear in active queues.
"""

from datetime import datetime, timedelta
from typing import Dict, List
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from opsdesk.backend.app.core.models import Ticket, AuditEvent, utcnow
from opsdesk.backend.app.core.config import settings


def archive_old_closed_tickets(
    db: Session,
    days_threshold: int | None = None,
    dry_run: bool = False
) -> Dict:
    """
    Archive closed tickets older than the specified threshold.
    
    Args:
        db: Database session
        days_threshold: Archive tickets closed more than N days ago
                       (defaults to ARCHIVE_RETENTION_DAYS from config)
        dry_run: If True, return what would be archived without actually archiving
        
    Returns:
        {
            "archived_count": int,
            "dry_run": bool,
            "threshold_days": int,
            "cutoff_date": str,
            "ticket_refs": List[str]
        }
    """
    # Use config default if not specified
    if days_threshold is None:
        days_threshold = settings.ARCHIVE_RETENTION_DAYS
    
    # Calculate cutoff date
    cutoff_date = utcnow() - timedelta(days=days_threshold)
    
    # Find closed tickets older than threshold that aren't already archived
    candidates = db.query(Ticket).filter(
        and_(
            Ticket.status == "closed",
            Ticket.closed_at.is_not(None),
            Ticket.closed_at < cutoff_date,
            Ticket.archived == False
        )
    ).all()
    
    ticket_refs = [t.ref for t in candidates]
    archived_count = len(candidates)
    
    if not dry_run and archived_count > 0:
        # Mark tickets as archived
        for ticket in candidates:
            ticket.archived = True
            ticket.archived_at = utcnow()
            ticket.updated_at = utcnow()  # Trigger updated_at
        
        db.commit()
    
    return {
        "archived_count": archived_count,
        "dry_run": dry_run,
        "threshold_days": days_threshold,
        "cutoff_date": cutoff_date.isoformat(),
        "ticket_refs": ticket_refs
    }


def get_archive_statistics(db: Session) -> Dict:
    """
    Get statistics about archived tickets.
    
    Returns:
        {
            "total_archived": int,
            "oldest_archived": str (ISO datetime),
            "newest_archived": str (ISO datetime),
            "by_status": Dict[str, int]
        }
    """
    archived_tickets = db.query(Ticket).filter(Ticket.archived == True).all()
    
    total = len(archived_tickets)
    
    if total == 0:
        return {
            "total_archived": 0,
            "oldest_archived": None,
            "newest_archived": None,
            "by_status": {}
        }
    
    # Find date ranges
    archived_dates = [t.archived_at for t in archived_tickets if t.archived_at]
    oldest = min(archived_dates) if archived_dates else None
    newest = max(archived_dates) if archived_dates else None
    
    # Count by status
    by_status = {}
    for ticket in archived_tickets:
        status = ticket.status
        by_status[status] = by_status.get(status, 0) + 1
    
    return {
        "total_archived": total,
        "oldest_archived": oldest.isoformat() if oldest else None,
        "newest_archived": newest.isoformat() if newest else None,
        "by_status": by_status
    }


def search_archived_tickets(
    db: Session,
    query: str,
    limit: int = 50
) -> List[Ticket]:
    """
    Search archived tickets by TBOH or ticket reference.
    
    Args:
        db: Database session
        query: Search term (TBOH or reference)
        limit: Maximum results to return
        
    Returns:
        List of matching archived tickets
    """
    q = query.strip()
    
    results = db.query(Ticket).filter(
        and_(
            Ticket.archived == True,
            or_(
                Ticket.tboh.ilike(f"%{q}%"),
                Ticket.ref.ilike(f"%{q}%"),
                Ticket.title.ilike(f"%{q}%")
            )
        )
    ).limit(limit).all()
    
    return results
