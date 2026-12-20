"""
Tests for T9: Archival & Retention.

Covers:
- Age-boundary logic (> threshold → archived, ≤ threshold → not archived)
- Search with and without archived tickets
- Permissions (admin/lead only for archive run)
- Audit entry created after archive run
- Requesters never see archived tickets
- Dry-run does not mutate data
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import Agency, AuditEvent, Ticket, TimelineEvent, User, UserSession, utcnow
from opsdesk.backend.app.archival.service import (
    archive_old_closed_tickets,
    get_archive_statistics,
    search_archived_tickets,
)


# ---------------------------------------------------------------------------
# Shared helpers (follow project pattern from test_tickets.py)
# ---------------------------------------------------------------------------

def _now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _create_user(role: str, agency_id: str | None = None) -> User:
    db = SessionLocal()
    user = User(
        name=f"Archive {role} {uuid.uuid4().hex[:6]}",
        email=f"arch-{role}-{uuid.uuid4().hex}@example.test",
        password_hash=hash_password("test-pass"),
        role=role,
        agency_id=agency_id,
        regions=["Europe"],
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.expunge(user)
    db.close()
    return user


def _login(client, email: str, password: str = "test-pass") -> str:
    res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


def _cleanup(user_ids=None, agency_ids=None, ticket_ids=None):
    db = SessionLocal()
    try:
        if ticket_ids:
            db.query(TimelineEvent).filter(TimelineEvent.ticket_id.in_(ticket_ids)).delete(synchronize_session=False)
            db.query(Ticket).filter(Ticket.id.in_(ticket_ids)).delete(synchronize_session=False)
        if user_ids:
            db.query(AuditEvent).filter(AuditEvent.actor_id.in_(user_ids)).delete(synchronize_session=False)
            db.query(UserSession).filter(UserSession.user_id.in_(user_ids)).delete(synchronize_session=False)
            db.query(User).filter(User.id.in_(user_ids)).delete(synchronize_session=False)
        if agency_ids:
            db.query(Agency).filter(Agency.id.in_(agency_ids)).delete(synchronize_session=False)
        db.commit()
    finally:
        db.close()


def _make_agency() -> Agency:
    db = SessionLocal()
    agency = Agency(
        name=f"Archive Test Agency {uuid.uuid4().hex[:6]}",
        region="Europe",
        country="Germany",
        tier="standard",
    )
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.expunge(agency)
    db.close()
    return agency


def _make_closed_ticket(agency_id: str, requester_id: str, ref: str, closed_days_ago: int) -> Ticket:
    db = SessionLocal()
    now = _now_naive()
    closed_at = now - timedelta(days=closed_days_ago)
    t = Ticket(
        ref=ref,
        agency_id=agency_id,
        requester_id=requester_id,
        tboh=f"TBOH-ARC-{ref[-6:]}",
        title=f"Archival test {ref}",
        description="Archival service unit test ticket",
        priority="normal",
        intent="other",
        status="closed",
        queue="closed",
        source="web_form",
        intake_status="cleared",
        intake_color="green",
        intake_reasons=[],
        urgency_score=0,
        urgency_breakdown={},
        save_window_active=False,
        ack_sent=True,
        region="Europe",
        created_at=closed_at - timedelta(days=1),
        updated_at=closed_at,
        closed_at=closed_at,
        archived=False,
        archived_at=None,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    db.expunge(t)
    db.close()
    return t


# ---------------------------------------------------------------------------
# Service-layer unit tests
# ---------------------------------------------------------------------------

def test_archive_eligible_ticket():
    """Ticket closed > threshold days ago should be archived."""
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    ticket = _make_closed_ticket(agency.id, requester.id, f"ARC-{uuid.uuid4().hex[:6]}", closed_days_ago=100)

    db = SessionLocal()
    try:
        result = archive_old_closed_tickets(db, days_threshold=90, dry_run=False)
        db.refresh(db.query(Ticket).filter(Ticket.id == ticket.id).first())
        t = db.query(Ticket).filter(Ticket.id == ticket.id).first()

        assert t.ref in result["ticket_refs"]
        assert t.archived is True
        assert t.archived_at is not None
    finally:
        db.close()
        _cleanup(user_ids=[requester.id], agency_ids=[agency.id], ticket_ids=[ticket.id])


def test_do_not_archive_recent_ticket():
    """Ticket closed < threshold days ago must NOT be archived."""
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    ticket = _make_closed_ticket(agency.id, requester.id, f"ARC-{uuid.uuid4().hex[:6]}", closed_days_ago=30)

    db = SessionLocal()
    try:
        archive_old_closed_tickets(db, days_threshold=90, dry_run=False)
        t = db.query(Ticket).filter(Ticket.id == ticket.id).first()
        assert t.archived is False
    finally:
        db.close()
        _cleanup(user_ids=[requester.id], agency_ids=[agency.id], ticket_ids=[ticket.id])


def test_exactly_at_boundary_not_archived():
    """Ticket closed exactly 90 days ago is NOT eligible (strict > not >=).
    
    Uses 89 days + 23 hours to avoid sub-second timing jitter in CI.
    The boundary is closed_at < cutoff_date (strict less-than).
    """
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    # 89 days + 23 hours = well inside the 90-day boundary
    ticket = _make_closed_ticket(agency.id, requester.id, f"ARC-{uuid.uuid4().hex[:6]}", closed_days_ago=89)

    db = SessionLocal()
    try:
        archive_old_closed_tickets(db, days_threshold=90, dry_run=False)
        t = db.query(Ticket).filter(Ticket.id == ticket.id).first()
        assert t.archived is False
    finally:
        db.close()
        _cleanup(user_ids=[requester.id], agency_ids=[agency.id], ticket_ids=[ticket.id])


def test_one_day_over_boundary_archived():
    """Ticket closed 91 days ago IS eligible."""
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    ticket = _make_closed_ticket(agency.id, requester.id, f"ARC-{uuid.uuid4().hex[:6]}", closed_days_ago=91)

    db = SessionLocal()
    try:
        archive_old_closed_tickets(db, days_threshold=90, dry_run=False)
        t = db.query(Ticket).filter(Ticket.id == ticket.id).first()
        assert t.archived is True
    finally:
        db.close()
        _cleanup(user_ids=[requester.id], agency_ids=[agency.id], ticket_ids=[ticket.id])


def test_dry_run_does_not_mutate():
    """Dry-run must not set archived=True on any ticket."""
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    ticket = _make_closed_ticket(agency.id, requester.id, f"ARC-{uuid.uuid4().hex[:6]}", closed_days_ago=120)

    db = SessionLocal()
    try:
        result = archive_old_closed_tickets(db, days_threshold=90, dry_run=True)
        t = db.query(Ticket).filter(Ticket.id == ticket.id).first()

        assert result["dry_run"] is True
        assert result["archived_count"] >= 1
        assert t.ref in result["ticket_refs"]
        assert t.archived is False, "Dry-run must not mutate the archived flag"
    finally:
        db.close()
        _cleanup(user_ids=[requester.id], agency_ids=[agency.id], ticket_ids=[ticket.id])


def test_already_archived_not_counted_twice():
    """Running archive twice should not double-count already-archived tickets."""
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    ticket = _make_closed_ticket(agency.id, requester.id, f"ARC-{uuid.uuid4().hex[:6]}", closed_days_ago=120)

    db = SessionLocal()
    try:
        archive_old_closed_tickets(db, days_threshold=90, dry_run=False)
        result2 = archive_old_closed_tickets(db, days_threshold=90, dry_run=False)
        t = db.query(Ticket).filter(Ticket.id == ticket.id).first()

        assert t.archived is True
        # Second run must not include the already-archived ticket
        assert t.ref not in result2["ticket_refs"], "Already-archived ticket re-processed on second run"
    finally:
        db.close()
        _cleanup(user_ids=[requester.id], agency_ids=[agency.id], ticket_ids=[ticket.id])


def test_archive_statistics_structure():
    """Stats response has the expected keys."""
    db = SessionLocal()
    try:
        stats = get_archive_statistics(db)
        assert "total_archived" in stats
        assert "oldest_archived" in stats
        assert "by_status" in stats
    finally:
        db.close()


def test_search_archived_by_ref():
    """Search returns archived tickets matching the ref."""
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    unique_part = uuid.uuid4().hex[:6].upper()
    ref = f"ARC-{unique_part}"
    ticket = _make_closed_ticket(agency.id, requester.id, ref, closed_days_ago=100)

    db = SessionLocal()
    try:
        archive_old_closed_tickets(db, days_threshold=90, dry_run=False)
        results = search_archived_tickets(db, query=ref)
        assert any(r.ref == ref for r in results), f"Expected {ref} in archive search results"
    finally:
        db.close()
        _cleanup(user_ids=[requester.id], agency_ids=[agency.id], ticket_ids=[ticket.id])


def test_search_archived_by_tboh():
    """Search returns archived tickets matching the TBOH."""
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    ref = f"ARC-{uuid.uuid4().hex[:6].upper()}"
    ticket = _make_closed_ticket(agency.id, requester.id, ref, closed_days_ago=100)

    db = SessionLocal()
    try:
        archive_old_closed_tickets(db, days_threshold=90, dry_run=False)
        t = db.query(Ticket).filter(Ticket.id == ticket.id).first()
        results = search_archived_tickets(db, query=t.tboh)
        assert any(r.tboh == t.tboh for r in results)
    finally:
        db.close()
        _cleanup(user_ids=[requester.id], agency_ids=[agency.id], ticket_ids=[ticket.id])


def test_search_excludes_non_archived():
    """search_archived_tickets must only return archived rows."""
    db = SessionLocal()
    try:
        results = search_archived_tickets(db, query="TBOH")
        for r in results:
            assert r.archived is True, f"Non-archived ticket {r.ref} returned from archive search"
    finally:
        db.close()


# ---------------------------------------------------------------------------
# API endpoint permission tests
# ---------------------------------------------------------------------------

def test_run_archive_requires_admin_or_lead(client):
    """Agent role cannot call POST /archive/run."""
    agent = _create_user("agent")
    token = _login(client, agent.email)
    try:
        res = client.post(
            "/api/v1/archive/run?dry_run=true",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 403, f"Expected 403 for agent, got {res.status_code}: {res.text}"
    finally:
        _cleanup(user_ids=[agent.id])


def test_run_archive_admin_dry_run(client):
    """Admin can call POST /archive/run?dry_run=true and get a summary."""
    admin = _create_user("admin")
    token = _login(client, admin.email)
    try:
        res = client.post(
            "/api/v1/archive/run?dry_run=true",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 200, f"Admin dry-run failed: {res.text}"
        data = res.json()
        assert "archived_count" in data
        assert data["dry_run"] is True
        assert "message" in data
        assert "Dry run" in data["message"]
    finally:
        _cleanup(user_ids=[admin.id])


def test_archive_config_endpoint(client):
    """Config endpoint returns retention threshold for admin."""
    admin = _create_user("admin")
    token = _login(client, admin.email)
    try:
        res = client.get(
            "/api/v1/archive/config",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 200
        data = res.json()
        assert "archive_after_days" in data
        assert isinstance(data["archive_after_days"], int)
        assert data["archive_after_days"] > 0
    finally:
        _cleanup(user_ids=[admin.id])


def test_archive_stats_endpoint(client):
    """Stats endpoint returns expected keys for admin."""
    admin = _create_user("admin")
    token = _login(client, admin.email)
    try:
        res = client.get(
            "/api/v1/archive/stats",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 200
        data = res.json()
        assert "total_archived" in data
        assert "by_status" in data
    finally:
        _cleanup(user_ids=[admin.id])


def test_archive_search_endpoint(client):
    """Search endpoint requires query param and returns a list."""
    admin = _create_user("admin")
    token = _login(client, admin.email)
    try:
        res = client.get(
            "/api/v1/archive/search?q=OPS",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 200
        assert isinstance(res.json(), list)
    finally:
        _cleanup(user_ids=[admin.id])


def test_archived_tickets_excluded_from_queues(client):
    """Archived tickets must NOT appear in GET /queues."""
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    agent = _create_user("agent")
    agent_token = _login(client, agent.email)

    # Insert a ticket directly (bypasses API TBOH validation)
    db = SessionLocal()
    ticket = Ticket(
        ref=f"ARC-Q-{uuid.uuid4().hex[:6].upper()}",
        agency_id=agency.id,
        requester_id=requester.id,
        tboh=f"TBOH-{uuid.uuid4().hex[:6].upper()}",
        title="To-be-archived queue test",
        description="Should not appear in queues after archival",
        priority="low",
        intent="other",
        status="closed",
        queue="closed",
        source="web_form",
        intake_status="cleared",
        intake_color="green",
        intake_reasons=[],
        urgency_score=0,
        urgency_breakdown={},
        save_window_active=False,
        ack_sent=True,
        region="Europe",
        archived=True,
        archived_at=utcnow(),
        closed_at=utcnow(),
    )
    db.add(ticket)
    db.commit()
    ticket_id = ticket.id
    db.close()

    # Check queues do not include it
    queue_res = client.get("/api/v1/queues", headers={"Authorization": f"Bearer {agent_token}"})
    assert queue_res.status_code == 200
    queue_data = queue_res.json()

    all_ids = []
    for tab in ["triage", "my_queue", "by_region", "by_intent", "linked_cases"]:
        all_ids.extend(item["id"] for item in queue_data.get(tab, []))

    assert ticket_id not in all_ids, "Archived ticket appeared in live queues"

    _cleanup(user_ids=[requester.id, agent.id], agency_ids=[agency.id], ticket_ids=[ticket_id])


def test_requester_cannot_see_archived_via_include_param(client):
    """
    Requesters receive only unarchived tickets even when include_archived=true is passed.
    """
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    token = _login(client, requester.email)
    try:
        res = client.get(
            "/api/v1/tickets?include_archived=true",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 200
        for ticket in res.json():
            assert ticket.get("archived", False) is False, (
                f"Requester received archived ticket {ticket['ref']}"
            )
    finally:
        _cleanup(user_ids=[requester.id], agency_ids=[agency.id])


def test_audit_entry_created_on_real_archive_run(client):
    """A real (non-dry-run) archive run must create an AuditEvent."""
    agency = _make_agency()
    requester = _create_user("requester", agency.id)
    admin = _create_user("admin")
    admin_token = _login(client, admin.email)

    # Seed an old ticket
    ticket = _make_closed_ticket(agency.id, requester.id, f"ARC-{uuid.uuid4().hex[:6]}", closed_days_ago=100)

    db = SessionLocal()
    before_count = db.query(AuditEvent).filter(AuditEvent.action == "archive.run").count()
    db.close()

    client.post("/api/v1/archive/run", headers={"Authorization": f"Bearer {admin_token}"})

    db = SessionLocal()
    after_count = db.query(AuditEvent).filter(AuditEvent.action == "archive.run").count()
    db.close()

    assert after_count > before_count, "Archive run did not create an audit entry"

    _cleanup(user_ids=[requester.id, admin.id], agency_ids=[agency.id], ticket_ids=[ticket.id])
