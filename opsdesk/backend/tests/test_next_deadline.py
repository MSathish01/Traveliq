"""
Test next deadline calculation logic for T1.

Tests the get_next_deadline_info function which determines
the earliest of check-in, LCD, or departure dates.
Uses the project-standard pattern (SessionLocal, no conftest fixtures).
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import Agency, Ticket, User, utcnow
from opsdesk.backend.app.sla.service import get_next_deadline_info


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _make_ticket(check_in_at=None, lcd_at=None) -> dict:
    """Create a minimal Ticket-like namespace for unit testing."""
    class FakeTicket:
        pass
    t = FakeTicket()
    t.check_in_at = check_in_at
    t.lcd_at = lcd_at
    return t


def test_next_deadline_check_in_earliest():
    """Check-in is selected when it's earlier than LCD."""
    now = _now()
    t = _make_ticket(check_in_at=now + timedelta(hours=5), lcd_at=now + timedelta(hours=10))
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is True
    assert result["deadline_type"] == "check_in"
    assert pytest.approx(result["hours_until"], abs=0.2) == 5.0
    assert "Check-in in" in result["display_text"]


def test_next_deadline_lcd_earliest():
    """LCD is selected when it's earlier than check-in."""
    now = _now()
    t = _make_ticket(check_in_at=now + timedelta(hours=48), lcd_at=now + timedelta(hours=24))
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is True
    assert result["deadline_type"] == "lcd"
    assert pytest.approx(result["hours_until"], abs=0.2) == 24.0
    assert "LCD in" in result["display_text"]


def test_next_deadline_only_check_in():
    """Only check-in set."""
    now = _now()
    t = _make_ticket(check_in_at=now + timedelta(hours=12), lcd_at=None)
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is True
    assert result["deadline_type"] == "check_in"
    assert pytest.approx(result["hours_until"], abs=0.2) == 12.0


def test_next_deadline_only_lcd():
    """Only LCD set."""
    now = _now()
    t = _make_ticket(check_in_at=None, lcd_at=now + timedelta(hours=72))
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is True
    assert result["deadline_type"] == "lcd"
    assert pytest.approx(result["hours_until"], abs=0.2) == 72.0


def test_next_deadline_none_set():
    """Neither check-in nor LCD set."""
    now = _now()
    t = _make_ticket(check_in_at=None, lcd_at=None)
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is False
    assert result["deadline_type"] is None
    assert result["hours_until"] == 0
    assert result["display_text"] == "No upcoming deadline"


def test_next_deadline_all_past():
    """All deadlines in the past — treated as no upcoming deadline."""
    now = _now()
    t = _make_ticket(
        check_in_at=now - timedelta(hours=5),
        lcd_at=now - timedelta(hours=10),
    )
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is False
    assert result["hours_until"] == 0


def test_next_deadline_exactly_24_hours():
    """Boundary: exactly 24 hours until deadline."""
    now = _now()
    t = _make_ticket(check_in_at=now + timedelta(hours=24), lcd_at=None)
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is True
    assert pytest.approx(result["hours_until"], abs=0.2) == 24.0
    # 24h = 1.0 days in the display (hours >= 24 shows days)
    assert "1.0 days" in result["display_text"]


def test_next_deadline_exactly_72_hours():
    """Boundary: exactly 72 hours."""
    now = _now()
    t = _make_ticket(lcd_at=now + timedelta(hours=72))
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is True
    assert pytest.approx(result["hours_until"], abs=0.2) == 72.0
    # 72h = 3 days
    assert "3.0 days" in result["display_text"]


def test_next_deadline_exactly_7_days():
    """Boundary: exactly 7 days (168 hours)."""
    now = _now()
    t = _make_ticket(check_in_at=now + timedelta(days=7))
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is True
    assert pytest.approx(result["hours_until"], abs=0.5) == 168.0
    assert "7 days" in result["display_text"]


def test_next_deadline_less_than_hour():
    """Less than 1 hour — display in minutes."""
    now = _now()
    t = _make_ticket(check_in_at=now + timedelta(minutes=45))
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is True
    assert 0.6 <= result["hours_until"] <= 0.9
    # Display shows minutes when < 1h
    assert "m" in result["display_text"]  # e.g. "45m" or "44m" (rounding)


def test_next_deadline_timezone_handling():
    """UTC naive datetimes handled correctly."""
    now = _now()
    t = _make_ticket(check_in_at=now + timedelta(hours=6))
    result = get_next_deadline_info(t, now=now)
    assert result["has_deadline"] is True
    assert 5.8 <= result["hours_until"] <= 6.2


def test_next_deadline_in_ticket_response(client):
    """Integration: ticket API response includes next_deadline field."""
    from opsdesk.backend.app.auth_access.security import hash_password
    db = SessionLocal()
    agency = Agency(
        name=f"NDA Test Agency {uuid.uuid4().hex[:6]}",
        region="Europe",
        country="DE",
        tier="standard",
    )
    db.add(agency)
    db.commit()
    agency_id = agency.id  # capture id before closing session
    requester = User(
        name="NDA Req",
        email=f"nda-req-{uuid.uuid4().hex}@example.test",
        password_hash=hash_password("test-pass"),
        role="requester",
        agency_id=agency_id,
        regions=["Europe"],
    )
    db.add(requester)
    db.commit()
    requester_id = requester.id
    requester_email = requester.email
    db.close()

    # Login
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": requester_email, "password": "test-pass"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    now = datetime.now(timezone.utc)
    check_in = (now + timedelta(hours=8)).isoformat()

    tboh_ref = f"TBOH-{uuid.uuid4().int % 999000 + 1000:06d}"
    res = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency_id,
            "tboh": tboh_ref,
            "title": "Next Deadline API Test",
            "description": "Testing next_deadline in response",
            "priority": "high",
            "check_in_at": check_in,
            "region": "Europe",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code in (200, 201)  # 200=existing, 201=created
    ticket_id = res.json()["id"]

    detail_res = client.get(
        f"/api/v1/tickets/{ticket_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert detail_res.status_code == 200
    data = detail_res.json()
    assert "next_deadline" in data
    nd = data["next_deadline"]
    assert nd["has_deadline"] is True
    assert nd["deadline_type"] == "check_in"
    assert "Check-in in" in nd["display_text"]
    assert nd["hours_until"] > 0

    # Cleanup
    db = SessionLocal()
    from opsdesk.backend.app.core.models import TimelineEvent, UserSession, AuditEvent
    db.query(TimelineEvent).filter(TimelineEvent.ticket_id == ticket_id).delete(synchronize_session=False)
    db.query(Ticket).filter(Ticket.id == ticket_id).delete(synchronize_session=False)
    db.query(AuditEvent).filter(AuditEvent.actor_id == requester_id).delete(synchronize_session=False)
    db.query(UserSession).filter(UserSession.user_id == requester_id).delete(synchronize_session=False)
    db.query(User).filter(User.id == requester_id).delete(synchronize_session=False)
    db.query(Agency).filter(Agency.id == agency_id).delete(synchronize_session=False)
    db.commit()
    db.close()
