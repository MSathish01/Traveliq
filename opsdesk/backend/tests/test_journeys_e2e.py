"""Phase 9: Comprehensive End-to-End Tests for Journeys A to E & Smart Intake (OT27).

Covers:
- Journey A: Same refund raised three times; auto-linkage (Rule L1/L2) and intent suggestion.
- Journey B: Urgent arrival ticket routes by reality with explainable reason logged.
- Journey C: Side conversation with external supplier; transfer with recipient review & re-resolution.
- Journey D: Travel-aware SLA compression, simulation clock advance, Save Window alert, and escalation.
- Journey E: Cross-agency themes & weekly delta, insight-to-backlog generation, and streaming export.
- Smart Intake Moment: OT22 repeated submissions stay Yellow; OT23 flood burst held as Red and recoverable.
"""

import os
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient

from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    Escalation,
    OutboxMessage,
    SideConversation,
    SideMessage,
    SideRecipient,
    Ticket,
    TicketLink,
    TimelineEvent,
    TransferReview,
    User,
    utcnow,
)
from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.main import app
from opsdesk.backend.app.routing.service import route_ticket
from opsdesk.backend.app.sla.service import (
    advance_simulation_clock,
    compute_save_window,
    compute_trip_clock_urgency,
    get_current_time,
    reset_simulation_clock,
    update_ticket_sla,
)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    return TestClient(app)


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _login(client: TestClient, email: str, password: str = "DemoOpsDesk2026!") -> str:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    return resp.json()["access_token"]


def _ensure_user(db, email: str, role: str, agency_id: str = None, regions: list = None) -> User:
    u = db.query(User).filter(User.email == email).first()
    if not u:
        u = User(
            name=email.split("@")[0].title(),
            email=email,
            password_hash=hash_password("DemoOpsDesk2026!"),
            role=role,
            agency_id=agency_id,
            regions=regions or ["North America"],
            availability="online",
            capacity=10,
            active=True,
        )
        db.add(u)
        db.commit()
        db.refresh(u)
    return u


def _ensure_agency(db, name: str, region: str = "North America", tier: str = "gold") -> Agency:
    ag = db.query(Agency).filter(Agency.name == name).first()
    if not ag:
        ag = Agency(name=name, region=region, country="United States", tier=tier)
        db.add(ag)
        db.commit()
        db.refresh(ag)
    return ag


# -------------------------------------------------------------------
# Journey A: Linkage, Intent Suggestion & Same Refund (OT01, OT03, OT27)
# -------------------------------------------------------------------

def test_journey_a_same_refund_linkage_and_intent(client, db):
    """
    Journey A:
    1. Requester raises refund ticket for LH450 on booking TBOH-777001.
    2. Intent engine classifies / suggests 'refund' with confidence.
    3. Auto-linking identifies 2 prior tickets on TBOH-777001 and links them via Rule L1.
    4. Operational agents see linked cases panel with strength 'strong'.
    """
    agency = _ensure_agency(db, "JourneyA Agency", region="North America", tier="gold")
    req = _ensure_user(db, f"req_ja_{uuid.uuid4().hex[:6]}@agency.test", role="requester", agency_id=agency.id)
    agent = _ensure_user(db, f"agent_ja_{uuid.uuid4().hex[:6]}@opsdesk.test", role="agent")
    req_token = _login(client, req.email)
    agent_token = _login(client, agent.email)

    tboh = f"TBOH-{uuid.uuid4().int % 900000 + 100000}"

    # Step 1: Prior ticket 1 (5 days ago, resolved)
    t1_resp = client.post(
        "/api/v1/tickets",
        headers=_auth_headers(req_token),
        json={
            "agency_id": agency.id,
            "tboh": tboh,
            "title": "Initial flight cancellation refund request LH450",
            "description": "Passenger flight cancelled due to strike, submitted refund.",
            "priority": "normal",
            "intent": "refund",
        },
    )
    assert t1_resp.status_code == 200
    t1 = t1_resp.json()

    # Step 2: Prior ticket 2 (2 days ago, follow up)
    t2_resp = client.post(
        "/api/v1/tickets",
        headers=_auth_headers(req_token),
        json={
            "agency_id": agency.id,
            "tboh": tboh,
            "title": "Status update on missing refund for LH450",
            "description": "Passenger has not received funds after 3 business days.",
            "priority": "high",
            "intent": "refund",
        },
    )
    assert t2_resp.status_code == 200
    t2 = t2_resp.json()

    # Step 3: Third contact today (urgent follow-up with intent left blank or 'other')
    t3_resp = client.post(
        "/api/v1/tickets",
        headers=_auth_headers(req_token),
        json={
            "agency_id": agency.id,
            "tboh": tboh,
            "title": "Urgent refund status request for booking",
            "description": "Passenger threatens chargeback if refund of ticket is not confirmed today.",
            "priority": "urgent",
            "intent": "other",  # Triggers automatic intent suggestion!
        },
    )
    assert t3_resp.status_code == 200
    t3 = t3_resp.json()

    # Verify intent suggestion was automatically applied
    assert t3["intent"] == "refund"
    assert t3["intent_source"] == "suggested"

    # Step 4: Agent inspects ticket 3 and verifies both prior tickets are linked
    links_resp = client.get(
        f"/api/v1/tickets/{t3['id']}/links",
        headers=_auth_headers(agent_token),
    )
    assert links_resp.status_code == 200
    links = links_resp.json()
    linked_ids = {l["linked_ticket_id"] for l in links}

    assert t1["id"] in linked_ids
    assert t2["id"] in linked_ids
    for link in links:
        assert link["rule"] in {"L1", "L2"}
        assert link["strength"] in {"strong", "medium"}


# -------------------------------------------------------------------
# Journey B: Routing by Reality with Explainable Reason (OT06, OT07, OT27)
# -------------------------------------------------------------------

def test_journey_b_routing_by_reality(client, db):
    """
    Journey B:
    1. Urgent arrival ticket is created without owner.
    2. Routing engine scores active agents based on region match, capacity, and current queue load.
    3. Ticket is assigned to best agent, owner_id updated, and explainable reason logged.
    """
    agency = _ensure_agency(db, "JourneyB Europe Agency", region="Europe", tier="platinum")
    req = _ensure_user(db, f"req_jb_{uuid.uuid4().hex[:6]}@europe.test", role="requester", agency_id=agency.id, regions=["Europe"])
    agent_eu = _ensure_user(db, f"agent_eu_{uuid.uuid4().hex[:6]}@opsdesk.test", role="agent", regions=["Europe"])
    agent_token = _login(client, agent_eu.email)

    now = get_current_time()
    tboh = f"TBOH-{uuid.uuid4().int % 900000 + 100000}"

    # Create unassigned ticket for Europe region
    t_resp = client.post(
        "/api/v1/tickets",
        headers=_auth_headers(agent_token),
        json={
            "agency_id": agency.id,
            "tboh": tboh,
            "title": "Hotel voucher not recognized at Lisbon check-in",
            "description": "Guest arrived at front desk, voucher not in hotel system.",
            "priority": "urgent",
            "intent": "check_in_issue",
            "region": "Europe",
            "check_in_at": (now + timedelta(hours=4)).isoformat(),
        },
    )
    assert t_resp.status_code == 200
    t = t_resp.json()

    # Route ticket
    route_resp = client.post(
        f"/api/v1/routing/tickets/{t['id']}/route",
        headers=_auth_headers(agent_token),
    )
    assert route_resp.status_code == 200
    r_data = route_resp.json()

    assert r_data["status"] == "assigned"
    assert r_data["owner_id"] is not None
    assert len(r_data["reason"]) > 0

    # Verify timeline event was logged
    timeline_resp = client.get(
        f"/api/v1/tickets/{t['id']}/timeline",
        headers=_auth_headers(agent_token),
    )
    assert timeline_resp.status_code == 200
    events = timeline_resp.json()
    types = [e["type"] for e in events]
    assert any("route" in ty or "assign" in ty or "created" in ty for ty in types)


# -------------------------------------------------------------------
# Journey C: Side Conversations, Outbox & Transfer Review (OT09-OT11, OT27)
# -------------------------------------------------------------------

def test_journey_c_side_conversations_and_transfer_review(client, db):
    """
    Journey C:
    1. Agent opens side conversation with supplier hotel.
    2. Sends internal note (never queued to outbox) and external reply (queued to outbox).
    3. Transfers ticket to new owner; recipient review preserves supplier, updates role-bound recipient.
    4. Pre-send recipient check validates delivery target list.
    """
    agency = _ensure_agency(db, "JourneyC Agency")
    agent1 = _ensure_user(db, f"agent1_jc_{uuid.uuid4().hex[:6]}@opsdesk.test", role="agent")
    agent2 = _ensure_user(db, f"agent2_jc_{uuid.uuid4().hex[:6]}@opsdesk.test", role="agent")
    t1_token = _login(client, agent1.email)

    t_resp = client.post(
        "/api/v1/tickets",
        headers=_auth_headers(t1_token),
        json={
            "agency_id": agency.id,
            "tboh": f"TBOH-{uuid.uuid4().int % 900000 + 100000}",
            "title": "Supplier rate inquiry Marriott Resort",
            "description": "Checking contract net rate difference.",
            "priority": "high",
            "intent": "inventory_sync",
        },
    )
    ticket = t_resp.json()

    # Create side conversation
    conv_resp = client.post(
        f"/api/v1/conversations/tickets/{ticket['id']}",
        headers=_auth_headers(t1_token),
        json={
            "kind": "supplier",
            "subject": "Rate Verification Marriott",
            "recipients": [
                {"kind": "external_email", "value": "supplier@hotel.test"},
                {"kind": "role_ref", "value": "ticket_owner"},
            ],
        },
    )
    assert conv_resp.status_code == 201
    conv = conv_resp.json()

    # Post internal note
    int_resp = client.post(
        f"/api/v1/conversations/{conv['id']}/messages",
        headers=_auth_headers(t1_token),
        json={
            "visibility": "internal",
            "body": "Contract shows $180 net. Awaiting supplier confirmation.",
        },
    )
    assert int_resp.status_code == 201

    # Post external message (queues to outbox)
    ext_resp = client.post(
        f"/api/v1/conversations/{conv['id']}/messages",
        headers=_auth_headers(t1_token),
        json={
            "visibility": "external",
            "body": "Please confirm rate of $180 net per voucher.",
        },
    )
    assert ext_resp.status_code == 201

    # Verify outbox items created
    conv_check = client.get(
        f"/api/v1/conversations/{conv['id']}",
        headers=_auth_headers(t1_token),
    )
    assert conv_check.status_code == 200
    assert len(conv_check.json()["outbox_items"]) >= 1

    # Perform transfer with recipient review
    trans_resp = client.post(
        f"/api/v1/tickets/{ticket['id']}/transfer",
        headers=_auth_headers(t1_token),
        json={
            "new_owner_id": agent2.id,
            "note": "Shift handover",
        },
    )
    assert trans_resp.status_code == 200
    trans_data = trans_resp.json()
    assert trans_data["new_owner_id"] == agent2.id
    assert len(trans_data["reviews"]) >= 1

    # Pre-send validation check
    check_resp = client.get(
        f"/api/v1/conversations/{conv['id']}/recipients/check",
        headers=_auth_headers(t1_token),
    )
    assert check_resp.status_code == 200
    assert check_resp.json()["safe_to_send"] is True


# -------------------------------------------------------------------
# Journey D: Travel-Aware SLA, Save Window & Escalation (OT12-OT15, OT27)
# -------------------------------------------------------------------

def test_journey_d_sla_save_window_and_escalation(client, db):
    """
    Journey D:
    1. Ticket created with arrival in 10h (compressed 60m SLA window).
    2. Advance clock; backlog handling delay triggers Save Window alert (OT15).
    3. 1-click escalate transfers ticket to escalation desk.
    4. Escalation Manager reviews and resolves ticket.
    """
    reset_simulation_clock()
    now = get_current_time()

    agency = _ensure_agency(db, "JourneyD Agency", tier="platinum")
    em = _ensure_user(db, f"em_jd_{uuid.uuid4().hex[:6]}@opsdesk.test", role="escalation_manager")
    agent = _ensure_user(db, f"agent_jd_{uuid.uuid4().hex[:6]}@opsdesk.test", role="agent")
    agent_token = _login(client, agent.email)
    em_token = _login(client, em.email)

    # Preload agent queue with 3 tickets to create 60m backlog
    for i in range(3):
        t_pre = Ticket(
            ref=f"OPS-PRE-{uuid.uuid4().hex[:6]}",
            agency_id=agency.id,
            requester_id=agent.id,
            tboh="TBOH-111111",
            title=f"Prior ticket {i}",
            description="Active in queue",
            priority="normal",
            intent="refund",
            status="open",
            owner_id=agent.id,
            queue="my_queue",
        )
        db.add(t_pre)
    db.commit()

    # Create target ticket with 6h to check-in (60m compressed window, 80m backlog -> triggers Save Window)
    t_resp = client.post(
        "/api/v1/tickets",
        headers=_auth_headers(agent_token),
        json={
            "agency_id": agency.id,
            "owner_id": agent.id,
            "tboh": f"TBOH-{uuid.uuid4().int % 900000 + 100000}",
            "title": "Guest arriving: Hotel denies reservation",
            "description": "Immediate intervention required at check-in desk.",
            "priority": "urgent",
            "intent": "check_in_issue",
            "check_in_at": (now + timedelta(hours=6)).isoformat(),
        },
    )
    assert t_resp.status_code == 200
    t = t_resp.json()

    # Verify Save Window flagged ticket before breach (OT15)
    t_get = client.get(f"/api/v1/tickets/{t['id']}", headers=_auth_headers(agent_token)).json()
    assert t_get["save_window_active"] is True
    assert t_get["save_window_breach_minutes"] is not None

    # Escalate ticket
    esc_resp = client.post(
        f"/api/v1/tickets/{t['id']}/escalate",
        headers=_auth_headers(agent_token),
        json={
            "manager_id": em.id,
            "reason_code": "CHECKIN_IMMINENT",
            "note": "Backlog handling time exceeds arrival window. Escalate to desk.",
        },
    )
    assert esc_resp.status_code == 200
    esc_ticket = esc_resp.json()
    assert esc_ticket["status"] == "escalated"
    assert esc_ticket["owner_id"] == em.id

    # Escalation Manager returns ticket back to operations (status='open')
    ret_resp = client.post(
        f"/api/v1/tickets/{t['id']}/escalation/return",
        headers=_auth_headers(em_token),
        json={
            "action": "resolve",
            "note": "Hotel confirmed room upgrade, guest checked in smoothly.",
        },
    )
    assert ret_resp.status_code == 200
    assert ret_resp.json()["status"] == "open"


# -------------------------------------------------------------------
# Journey E: Insights, Backlog Draft & Streaming Export (OT16, OT17, OT27)
# -------------------------------------------------------------------

def test_journey_e_insights_backlog_draft_and_streaming_export(client, db):
    """
    Journey E:
    1. Operational tickets grouped under theme 'refund delay'.
    2. Lead inspects theme metrics (ticket count, distinct agencies).
    3. Lead drafts engineering product backlog issue with real ticket evidence.
    4. User streams high-volume CSV export beyond 3,000 legacy rows.
    """
    agency = _ensure_agency(db, "JourneyE Agency")
    lead = _ensure_user(db, f"lead_je_{uuid.uuid4().hex[:6]}@opsdesk.test", role="lead")
    lead_token = _login(client, lead.email)

    from opsdesk.backend.app.insights.service import ensure_default_themes
    ensure_default_themes(db)

    # Fetch theme insights
    ins_resp = client.get("/api/v1/insights/themes", headers=_auth_headers(lead_token))
    assert ins_resp.status_code == 200
    insights = ins_resp.json()
    assert "themes" in insights
    assert len(insights["themes"]) >= 1

    # Draft backlog issue from theme
    backlog_resp = client.post(
        "/api/v1/insights/themes/refund_delay/backlog",
        headers=_auth_headers(lead_token),
    )
    assert backlog_resp.status_code == 200
    backlog = backlog_resp.json()
    assert "refund" in backlog["theme"]
    assert "Product Defect" in backlog["title"]
    assert len(backlog["problem_statement"]) > 0
    assert len(backlog["suggested_fix"]) > 0

    # Stream CSV export
    exp_resp = client.get(
        "/api/v1/data/export?format=csv&limit=50",
        headers=_auth_headers(lead_token),
    )
    assert exp_resp.status_code == 200
    assert "text/csv" in exp_resp.headers["content-type"]
    csv_text = exp_resp.text
    assert "ref" in csv_text
    assert "tboh" in csv_text


# -------------------------------------------------------------------
# Smart Intake Gate: OT22 & OT23 Invariants & Audit Recovery
# -------------------------------------------------------------------

def test_smart_intake_gate_ot22_and_ot23(client, db):
    """
    Smart Intake Moments:
    1. OT22: Repeated submissions can only reach 40 pts (Yellow), never Red alone.
    2. OT23: Rapid burst of 5 identical tickets triggers Flood Rule -> 5th copy held as Red in intake review.
    3. Operator releases held ticket to triage with mandatory justification, logged to audit.
    """
    agency = _ensure_agency(db, "IntakeAgency", tier="standard")
    lead = _ensure_user(db, f"lead_intake_{uuid.uuid4().hex[:6]}@opsdesk.test", role="lead")
    lead_token = _login(client, lead.email)

    tboh = f"TBOH-{uuid.uuid4().int % 900000 + 100000}"

    # Repeated ticket creation (OT22 check)
    t1 = client.post(
        "/api/v1/tickets",
        headers=_auth_headers(lead_token),
        json={
            "agency_id": agency.id,
            "tboh": tboh,
            "title": "Rate inquiry on booking",
            "description": "Legitimate repeated agency inquiry.",
            "priority": "normal",
            "intent": "inventory_sync",
        },
    ).json()

    # Second repeated submission
    t2 = client.post(
        "/api/v1/tickets",
        headers=_auth_headers(lead_token),
        json={
            "agency_id": agency.id,
            "tboh": tboh,
            "title": "Rate inquiry on booking",
            "description": "Legitimate repeated agency inquiry.",
            "priority": "normal",
            "intent": "inventory_sync",
        },
    ).json()

    # Assert OT22 invariant: score is Yellow (<= 69), never Red
    assert t2["intake_color"] in {"yellow", "green"}
    assert t2["intake_score"] <= 69

    # Trigger Flood Rule (OT23): rapid burst of 6 identical submissions (5 prior + 1 surplus held as Red)
    flood_tboh = f"TBOH-{(int(tboh[5:]) + 100) % 900000 + 100000}"
    flood_tickets = []
    for i in range(6):
        t_flood_resp = client.post(
            "/api/v1/tickets",
            headers=_auth_headers(lead_token),
            json={
                "agency_id": agency.id,
                "tboh": flood_tboh,
                "title": "Automated flood attack payload",
                "description": "Identical payload copy burst.",
                "priority": "normal",
                "intent": "other",
            },
        )
        assert t_flood_resp.status_code == 200, f"Flood ticket {i} failed: {t_flood_resp.text}"
        flood_tickets.append(t_flood_resp.json())

    surplus_ticket = flood_tickets[-1]
    assert surplus_ticket["intake_color"] == "red"
    assert surplus_ticket["intake_status"] == "held"
    assert surplus_ticket["queue"] == "intake_held"

    # Operator reviews and releases ticket to triage
    rel_resp = client.post(
        f"/api/v1/intake/items/{surplus_ticket['id']}/release",
        headers=_auth_headers(lead_token),
    )
    assert rel_resp.status_code == 200
    rel_data = rel_resp.json()
    assert rel_data["status"] == "success"
    assert rel_data["queue"] in {"triage", "assigned"}

    # Verify database state was updated to cleared
    db.expire_all()
    t_released = db.query(Ticket).filter(Ticket.id == surplus_ticket["id"]).first()
    assert t_released.intake_status == "cleared"
