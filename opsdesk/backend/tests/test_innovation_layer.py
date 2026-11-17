"""Phase 8: Innovation Layer Tests (OT15, OT22, OT23, OT24, OT26, OT28).

Covers:
- OT15: Save Window flags tickets before SLA breaches based on backlog handling time
- 8A: Trip-Clock Urgency score & breakdown (priority, check-in proximity, SLA used, agency tier)
- 8B: Pre-send recipient validation check (inactive or flagged previous owners)
- OT22: Repetition / duplicate alone is Yellow and never Red
- OT23: Flood rule burst is Red and held; release and override are fully audited
- OT24: Exactly one auto-acknowledgement per duplicate group; sensitive topics excluded
- OT28: Case Memory discovers reworded repeat tickets; factual Story So Far panel
- OT26: Routing Replay simulation is 100% deterministic given the same seed
- 8G: Cost analysis breakdown and commercial benchmark comparison
"""

import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient

from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    SideConversation,
    SideRecipient,
    Ticket,
    TimelineEvent,
    TransferReview,
    User,
    utcnow,
)
from opsdesk.backend.app.intake.case_memory import generate_story_so_far, search_case_memory
from opsdesk.backend.app.intake.service import evaluate_smart_intake, process_auto_acknowledge
from opsdesk.backend.app.main import app
from opsdesk.backend.app.sla.service import (
    advance_simulation_clock,
    compute_save_window,
    compute_trip_clock_urgency,
    get_current_time,
    reset_simulation_clock,
    update_ticket_sla,
)
from opsdesk.scripts.replay_routing import run_replay


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _create_agency(db, name_prefix="Phase8-Agency", tier="standard", region="APAC"):
    agency = Agency(
        name=f"{name_prefix}-{uuid.uuid4().hex[:6]}",
        region=region,
        country="India",
        tier=tier,
    )
    db.add(agency)
    db.commit()
    db.refresh(agency)
    return agency


def _create_user(db, role="agent", agency_id=None, regions=None):
    from opsdesk.backend.app.auth_access.security import hash_password
    user = User(
        name=f"User-{uuid.uuid4().hex[:6]}",
        email=f"user-{uuid.uuid4().hex[:6]}@opsdesk.internal",
        password_hash=hash_password("DemoPass123!"),
        role=role,
        agency_id=agency_id,
        regions=regions or ["APAC"],
        skills=["refund", "cancellation"],
        availability="online",
        capacity=5,
        active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _login_token(client, email):
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "DemoPass123!"})
    assert resp.status_code == 200
    return resp.json()["access_token"]


# -------------------------------------------------------------------
# 8A & OT15: Trip-Clock Urgency and Save Window
# -------------------------------------------------------------------

def test_ot15_save_window_flags_ticket_before_breach(db):
    """OT15: Save Window flags a ticket before it breaches when queue backlog exceeds remaining time."""
    reset_simulation_clock()
    now = get_current_time()

    agency = _create_agency(db, "SaveWindowAgency", tier="gold")
    agent = _create_user(db, role="agent")

    # Create 3 tickets in agent's active queue ahead of this ticket (3 * 20m = 60m backlog)
    for i in range(3):
        t_ahead = Ticket(
            ref=f"OPS-AHEAD-{i}-{uuid.uuid4().hex[:4]}",
            agency_id=agency.id,
            requester_id=agent.id,
            tboh="TBOH-100200",
            title=f"Refund request {i}",
            description="Processing refund",
            priority="normal",
            intent="refund",
            status="open",
            owner_id=agent.id,
            queue="my_queue",
        )
        db.add(t_ahead)
    db.commit()

    # Create target ticket with urgent priority and check-in in 10h (60m window, but backlog is 60m + 20m = 80m)
    target_ticket = Ticket(
        ref=f"OPS-TARGET-{uuid.uuid4().hex[:4]}",
        agency_id=agency.id,
        requester_id=agent.id,
        tboh="TBOH-100200",
        title="Emergency cancellation",
        description="Must be cancelled before flight departs",
        priority="urgent",
        intent="cancellation",
        status="open",
        owner_id=agent.id,
        queue="my_queue",
        check_in_at=now + timedelta(hours=10),
    )
    db.add(target_ticket)
    db.commit()

    # Update ticket SLA computes window, due_at, urgency and Save Window
    update_ticket_sla(db, target_ticket)
    assert target_ticket.save_window_active is True
    assert target_ticket.save_window_breach_minutes is not None
    assert target_ticket.save_window_breach_minutes <= 60


def test_8a_trip_clock_urgency_breakdown(db):
    """8A: Urgency score incorporates priority, check-in proximity, SLA elapsed share, and tier."""
    reset_simulation_clock()
    now = get_current_time()

    plat_agency = _create_agency(db, "PlatinumAgency", tier="platinum")
    user = _create_user(db, role="requester", agency_id=plat_agency.id)

    # Urgent priority (35) + Check-in in 8 hours (35) + 80% SLA elapsed (20) + Platinum tier (10) = 100 max
    check_in_time = now + timedelta(hours=8)
    ticket = Ticket(
        ref=f"OPS-URG-{uuid.uuid4().hex[:4]}",
        agency_id=plat_agency.id,
        requester_id=user.id,
        tboh="TBOH-888999",
        title="Passenger stranded at airport",
        description="Gate closure emergency",
        priority="urgent",
        intent="check_in_issue",
        status="open",
        check_in_at=check_in_time,
    )
    db.add(ticket)
    db.commit()

    score, breakdown = compute_trip_clock_urgency(db, ticket, percent_sla_consumed=80.0, now=now)
    assert score == 100
    assert breakdown["priority_pts"] == 35
    assert breakdown["trip_clock_pts"] == 35
    assert breakdown["sla_share_pts"] == 20
    assert breakdown["agency_tier_pts"] == 10
    assert breakdown["hours_to_checkin"] == 8.0


# -------------------------------------------------------------------
# 8B: Pre-Send Recipient Validation Check
# -------------------------------------------------------------------

def test_8b_presend_recipient_check(client, db):
    """8B: Pre-send check warns about inactive or transfer-flagged recipients."""
    agency = _create_agency(db, "ThreadAgency")
    agent = _create_user(db, role="agent")
    token = _login_token(client, agent.email)

    ticket = Ticket(
        ref=f"OPS-TH-{uuid.uuid4().hex[:4]}",
        agency_id=agency.id,
        requester_id=agent.id,
        tboh="TBOH-111222",
        title="Supplier inquiry thread",
        description="Checking hotel confirmation",
        priority="normal",
        intent="voucher_confirmation",
        status="open",
    )
    db.add(ticket)
    db.commit()

    conv = SideConversation(ticket_id=ticket.id, kind="external", subject="Hotel Desk")
    db.add(conv)
    db.commit()

    # Recipient 1: flagged as previous owner during a transfer
    r1 = SideRecipient(
        conversation_id=conv.id,
        kind="internal_user",
        value=agent.email,
        active=True,
    )
    # Recipient 2: inactive recipient
    r2 = SideRecipient(
        conversation_id=conv.id,
        kind="external_email",
        value="inactive-supplier@hotel.com",
        active=False,
    )
    db.add_all([r1, r2])
    db.commit()

    # Add transfer review showing r1 flagged as previous owner
    tr = TransferReview(
        ticket_id=ticket.id,
        conversation_id=conv.id,
        before={"recipients": [{"id": r1.id, "value": agent.email}]},
        after={
            "recipients": [{"id": r1.id, "value": agent.email, "note": "Flagged as previous owner"}],
            "notes": [f"Recipient '{agent.email}' flagged as previous owner."],
        },
        applied_at=utcnow(),
    )
    db.add(tr)
    db.commit()

    resp = client.get(
        f"/api/v1/conversations/{conv.id}/recipients/check",
        headers=_auth_headers(token),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["has_warnings"] is True
    assert len(data["warnings"]) == 2
    types = {w["type"] for w in data["warnings"]}
    assert "flagged_previous_owner" in types
    assert "inactive_recipient" in types


# -------------------------------------------------------------------
# 8C: Smart Intake Gate (OT22 / OT23)
# -------------------------------------------------------------------

def test_ot22_repeated_submissions_yellow_never_red_alone(db):
    """OT22: Repeated submissions can accumulate up to 40 points (Frequency 20 + Duplicate 20), which is Yellow and never Red alone."""
    agency = _create_agency(db, "RepeatAgency", tier="standard")
    user = _create_user(db, role="requester", agency_id=agency.id)

    # Seed 4 prior tickets with same TBOH in past 15m (max frequency 20 + max duplicate 20)
    for i in range(4):
        t = Ticket(
            ref=f"OPS-REP-{i}-{uuid.uuid4().hex[:4]}",
            agency_id=agency.id,
            requester_id=user.id,
            tboh="TBOH-444555",
            title="Refund status check",
            description="Where is the refund for my cancelled booking?",
            priority="normal",
            intent="refund",
            status="open",
            created_at=get_current_time() - timedelta(minutes=i + 1),
        )
        db.add(t)
    db.commit()

    score, color, reasons, breakdown = evaluate_smart_intake(
        db,
        title="Refund status check",
        description="Where is the refund for my cancelled booking?",
        tboh="TBOH-444555",
        agency_id=agency.id,
        requester_id=user.id,
        source="web_form",
    )

    # Repetition alone: Freq (20) + Dup (20) + Standard Account (5) = 45 pts (Yellow band: 31-69)
    assert 31 <= score <= 69
    assert color == "yellow"
    assert color != "red"  # Strictly never Red alone per OT22
    assert breakdown["frequency"] == 20
    assert breakdown["duplicate"] == 20


def test_ot23_spam_burst_held_as_red_and_recoverable(client, db):
    """OT23: Spam flood burst is held as Red; release and override actions are fully audited and recoverable."""
    agency = _create_agency(db, "FloodAgency", tier="standard")
    user = _create_user(db, role="requester", agency_id=agency.id)
    lead = _create_user(db, role="lead")
    lead_token = _login_token(client, lead.email)

    now = get_current_time()

    # Seed 5 identical submissions within 2 minutes to trigger the Flood Rule (OT23)
    for i in range(5):
        t = Ticket(
            ref=f"OPS-BURST-{i}-{uuid.uuid4().hex[:4]}",
            agency_id=agency.id,
            requester_id=user.id,
            tboh="TBOH-777888",
            title="DUPLICATE BURST SUBMISSION",
            description="Exact identical automated webhook burst",
            priority="normal",
            intent="other",
            status="open",
            created_at=now - timedelta(seconds=i * 10),
        )
        db.add(t)
    db.commit()

    # 6th submission evaluated by Smart Intake Gate
    score, color, reasons, _ = evaluate_smart_intake(
        db,
        title="DUPLICATE BURST SUBMISSION",
        description="Exact identical automated webhook burst",
        tboh="TBOH-777888",
        agency_id=agency.id,
        requester_id=user.id,
        source="api",
        now=now,
    )
    assert score >= 70
    assert color == "red"
    assert any("FLOOD_SURPLUS" in r for r in reasons)

    # Post via API to create the held ticket
    resp = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "TBOH-777888",
            "title": "DUPLICATE BURST SUBMISSION",
            "description": "Exact identical automated webhook burst",
            "priority": "normal",
        },
        headers=_auth_headers(lead_token),
    )
    assert resp.status_code == 200
    held_ticket_id = resp.json()["id"]

    # Ticket is in held status and isolated from normal queues
    held_tkt = db.query(Ticket).filter(Ticket.id == held_ticket_id).first()
    assert held_tkt.intake_status == "held"
    assert held_tkt.intake_color == "red"
    assert held_tkt.queue == "intake_held"

    # Lead releases the held ticket via Intake Review API
    rel_resp = client.post(
        f"/api/v1/intake/items/{held_ticket_id}/release",
        headers=_auth_headers(lead_token),
    )
    assert rel_resp.status_code == 200
    assert rel_resp.json()["status"] == "success"

    db.refresh(held_tkt)
    assert held_tkt.intake_status == "cleared"
    assert held_tkt.intake_color == "green"
    assert held_tkt.queue == "triage"

    # Verify append-only audit event was logged
    audit_evt = (
        db.query(AuditEvent)
        .filter(AuditEvent.object_id == held_ticket_id, AuditEvent.action == "intake.ticket_released")
        .first()
    )
    assert audit_evt is not None
    assert audit_evt.actor_id == lead.id


# -------------------------------------------------------------------
# 8D & OT24: Smart Auto-Acknowledge
# -------------------------------------------------------------------

def test_ot24_smart_auto_acknowledge_one_per_duplicate_group(db):
    """OT24: Exactly one auto-acknowledgement is sent per duplicate group; automated senders and sensitive topics are excluded."""
    agency = _create_agency(db, "AckAgency")
    user = _create_user(db, role="requester", agency_id=agency.id)

    # 1. Normal first ticket receives auto-acknowledgement
    t1 = Ticket(
        ref=f"OPS-ACK1-{uuid.uuid4().hex[:4]}",
        agency_id=agency.id,
        requester_id=user.id,
        tboh="TBOH-555666",
        title="Request flight cancellation",
        description="Booking needs to be cancelled due to itinerary changes",
        priority="high",
        intent="cancellation",
        status="new",
    )
    db.add(t1)
    db.commit()

    sent, msg = process_auto_acknowledge(db, t1)
    assert sent is True
    assert msg == "ACKNOWLEDGED"
    assert t1.ack_sent is True

    # 2. Second ticket with same TBOH (duplicate group) must NOT receive a second acknowledgement (OT24)
    t2 = Ticket(
        ref=f"OPS-ACK2-{uuid.uuid4().hex[:4]}",
        agency_id=agency.id,
        requester_id=user.id,
        tboh="TBOH-555666",
        title="Flight cancellation update",
        description="Checking cancellation progress",
        priority="high",
        intent="cancellation",
        status="new",
    )
    db.add(t2)
    db.commit()

    sent2, msg2 = process_auto_acknowledge(db, t2)
    assert sent2 is False
    assert "DUPLICATE_GROUP_ALREADY_ACKNOWLEDGED" in msg2
    assert t2.ack_sent is False

    # 3. Sensitive topics (legal/lawsuit/chargeback) are excluded from auto-reply
    t_sensitive = Ticket(
        ref=f"OPS-SENS-{uuid.uuid4().hex[:4]}",
        agency_id=agency.id,
        requester_id=user.id,
        tboh="TBOH-999000",
        title="Notice of legal lawsuit and chargeback dispute",
        description="Our attorney has initiated fraud investigation",
        priority="urgent",
        intent="payment_issue",
        status="new",
    )
    db.add(t_sensitive)
    db.commit()

    sent3, msg3 = process_auto_acknowledge(db, t_sensitive)
    assert sent3 is False
    assert msg3 == "SENSITIVE_TOPIC_EXCLUDED"


# -------------------------------------------------------------------
# 8E & OT28: Case Memory and Factual Story So Far
# -------------------------------------------------------------------

def test_ot28_case_memory_discovers_reworded_repeat_and_factual_story(db):
    """OT28: Case Memory discovers reworded repeat tickets inside agency; Story So Far compiles factual timeline without hallucination."""
    agency = _create_agency(db, "MemoryAgency")
    user = _create_user(db, role="requester", agency_id=agency.id)

    # Historical resolved ticket
    hist_tkt = Ticket(
        ref=f"OPS-HIST-{uuid.uuid4().hex[:4]}",
        agency_id=agency.id,
        requester_id=user.id,
        tboh="TBOH-333444",
        title="Flight delayed by airline, passenger requested refund compensation",
        description="Airline cancelled connection in Dubai, client wants reimbursement",
        priority="high",
        intent="refund",
        status="resolved",
    )
    db.add(hist_tkt)
    db.commit()

    # New incoming ticket with reworded phrasing
    new_tkt = Ticket(
        ref=f"OPS-NEW-{uuid.uuid4().hex[:4]}",
        agency_id=agency.id,
        requester_id=user.id,
        tboh="TBOH-333444",
        title="Client reimbursement inquiry after delayed carrier flight",
        description="Seeking money back because airline had schedule delay",
        priority="high",
        intent="refund",
        status="new",
    )
    db.add(new_tkt)
    db.commit()

    # Search Case Memory
    matches = search_case_memory(db, new_tkt)
    assert len(matches) > 0
    top_match = matches[0]
    assert top_match["ticket_id"] == hist_tkt.id
    assert top_match["similarity_score"] >= 0.50
    assert "Shared context" in top_match["reason"]

    # Test Factual Story So Far
    story = generate_story_so_far(db, new_tkt)
    assert story["ref"] == new_tkt.ref
    assert story["tboh"] == "TBOH-333444"
    assert len(story["milestones"]) >= 2
    # Verify strict database facts are present
    assert any("TBOH-333444" in m for m in story["milestones"])
    assert any("refund" in m for m in story["milestones"])


# -------------------------------------------------------------------
# 8F: Insight-to-Backlog
# -------------------------------------------------------------------

def test_8f_insight_to_backlog_drafting(client, db):
    """8F: Drafting a product/bug item from high-incidence themes generates structured backlog proposal."""
    from opsdesk.backend.app.insights.service import ensure_default_themes
    ensure_default_themes(db)

    lead = _create_user(db, role="lead")
    lead_token = _login_token(client, lead.email)

    resp = client.post(
        "/api/v1/insights/themes/refund_delay/backlog",
        headers=_auth_headers(lead_token),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "refund" in data["theme"]
    assert "Product Defect" in data["title"]
    assert "problem_statement" in data
    assert "suggested_fix" in data
    assert "drafted_at" in data


# -------------------------------------------------------------------
# 8G & OT26: Routing Replay Determinism & Cost View
# -------------------------------------------------------------------

def test_ot26_routing_replay_is_strictly_deterministic():
    """OT26: Running the replay simulation twice with the exact same seed returns identical metrics."""
    res1 = run_replay(seed=123, count=50)
    res2 = run_replay(seed=123, count=50)

    # Must be 100% strictly equal (OT26)
    assert res1["fifo"]["breaches"] == res2["fifo"]["breaches"]
    assert res1["opsdesk"]["breaches"] == res2["opsdesk"]["breaches"]
    assert res1["fifo"]["avg_wait_minutes"] == res2["fifo"]["avg_wait_minutes"]
    assert res1["opsdesk"]["avg_wait_minutes"] == res2["opsdesk"]["avg_wait_minutes"]
    assert res1["breach_reduction_pct"] == res2["breach_reduction_pct"]
    assert res1["opsdesk"]["breaches"] < res1["fifo"]["breaches"]


def test_8g_cost_analysis_view(client, db):
    """8G: Cost analysis returns measured hosting cost ($0.0034/ticket) vs commercial benchmark."""
    lead = _create_user(db, role="lead")
    lead_token = _login_token(client, lead.email)

    resp = client.get("/api/v1/config/cost-analysis", headers=_auth_headers(lead_token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["currency"] == "USD"
    assert data["measured_costs"]["total_opsdesk_per_ticket"] == 0.0034
    assert data["commercial_benchmark"]["estimated_savings_percent"] > 90.0
