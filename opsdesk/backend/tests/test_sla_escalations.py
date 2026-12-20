import uuid
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    Escalation,
    OutboxMessage,
    RegionCalendar,
    RoutingDecision,
    SideConversation,
    SideMessage,
    SideRecipient,
    SlaState,
    Ticket,
    TicketLink,
    TimelineEvent,
    TransferReview,
    User,
    UserSession,
)
from opsdesk.backend.app.sla.service import reset_simulation_clock


def create_test_user(
    role: str,
    agency_id: str | None = None,
    regions: list[str] | None = None,
) -> User:
    db = SessionLocal()
    user = User(
        name=f"{role.title()} {uuid.uuid4().hex[:6]}",
        email=f"{role}-{uuid.uuid4().hex}@example.test",
        password_hash=hash_password("test-password-123"),
        role=role,
        agency_id=agency_id,
        regions=regions or ["South-East Asia"],
        availability="online",
        capacity=6,
        shift_start="00:00",
        shift_end="23:59",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.expunge(user)
    db.close()
    return user


def cleanup_records(ticket_ids=None, user_ids=None, agency_ids=None):
    reset_simulation_clock()
    db = SessionLocal()
    try:
        t_ids = ticket_ids or []
        u_ids = user_ids or []
        a_ids = agency_ids or []
        if t_ids:
            db.query(Escalation).filter(Escalation.ticket_id.in_(t_ids)).delete(synchronize_session=False)
            db.query(SlaState).filter(SlaState.ticket_id.in_(t_ids)).delete(synchronize_session=False)
            db.query(OutboxMessage).filter(OutboxMessage.conversation_id.in_(
                db.query(SideConversation.id).filter(SideConversation.ticket_id.in_(t_ids))
            )).delete(synchronize_session=False)
            db.query(SideMessage).filter(SideMessage.conversation_id.in_(
                db.query(SideConversation.id).filter(SideConversation.ticket_id.in_(t_ids))
            )).delete(synchronize_session=False)
            db.query(SideRecipient).filter(SideRecipient.conversation_id.in_(
                db.query(SideConversation.id).filter(SideConversation.ticket_id.in_(t_ids))
            )).delete(synchronize_session=False)
            db.query(TransferReview).filter(TransferReview.ticket_id.in_(t_ids)).delete(synchronize_session=False)
            db.query(SideConversation).filter(SideConversation.ticket_id.in_(t_ids)).delete(synchronize_session=False)
            db.query(RoutingDecision).filter(RoutingDecision.ticket_id.in_(t_ids)).delete(synchronize_session=False)
            db.query(TicketLink).filter((TicketLink.ticket_id.in_(t_ids)) | (TicketLink.linked_ticket_id.in_(t_ids))).delete(synchronize_session=False)
            db.query(TimelineEvent).filter(TimelineEvent.ticket_id.in_(t_ids)).delete(synchronize_session=False)
            db.query(AuditEvent).filter(AuditEvent.object_id.in_(t_ids)).delete(synchronize_session=False)
            db.query(Ticket).filter(Ticket.id.in_(t_ids)).delete(synchronize_session=False)
        if u_ids:
            db.query(UserSession).filter(UserSession.user_id.in_(u_ids)).delete(synchronize_session=False)
            db.query(AuditEvent).filter(AuditEvent.actor_id.in_(u_ids)).delete(synchronize_session=False)
            db.query(User).filter(User.id.in_(u_ids)).delete(synchronize_session=False)
        if a_ids:
            db.query(Agency).filter(Agency.id.in_(a_ids)).delete(synchronize_session=False)
        db.commit()
    finally:
        db.close()


def test_ot12_sla_window_multipliers_and_holidays(client: TestClient):
    """OT12: SLA window follows priority, trip proximity multiplier, and regional holiday skipping."""
    reset_simulation_clock()
    db = SessionLocal()
    region_name = f"Holiday-Region-{uuid.uuid4().hex[:6]}"
    agency = Agency(name=f"Agency OT12 {uuid.uuid4().hex[:6]}", region=region_name, country="TestCountry")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    agency_id = agency.id
    db.expunge(agency)
    db.close()

    lead = create_test_user("lead", agency_id=agency_id)
    user_ids = [lead.id]
    ticket_ids = []

    try:
        login = client.post(
            "/api/v1/auth/login",
            json={"email": lead.email, "password": "test-password-123"},
        )
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Standard Normal Priority Ticket without check-in -> Base window = 24 hours (1440 min)
        t1_resp = client.post(
            "/api/v1/tickets",
            json={
                "agency_id": agency.id,
                "tboh": "TBOH-771101",
                "title": "Standard booking voucher inquiry",
                "description": "Guest has not received confirmation voucher.",
                "priority": "normal",
                "intent": "voucher_confirmation",
                "region": region_name,
            },
            headers=headers,
        )
        assert t1_resp.status_code == 200
        t1 = t1_resp.json()
        ticket_ids.append(t1["id"])

        sla1 = client.get(f"/api/v1/sla/tickets/{t1['id']}", headers=headers).json()
        assert sla1["window_minutes"] == 1440
        assert sla1["state"] == "on_track"

        # 2. Urgent ticket with Check-in < 24 hours away:
        # Base urgent = 240 mins. Multiplier for <24h is 0.25 -> 60 minutes!
        check_in_soon = (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
        t2_resp = client.post(
            "/api/v1/tickets",
            json={
                "agency_id": agency.id,
                "tboh": "TBOH-771102",
                "title": "Guest arriving in 8 hours at hotel",
                "description": "Hotel states booking is not in their system.",
                "priority": "urgent",
                "intent": "check_in_issue",
                "region": region_name,
                "check_in_at": check_in_soon,
            },
            headers=headers,
        )
        assert t2_resp.status_code == 200
        t2 = t2_resp.json()
        ticket_ids.append(t2["id"])

        sla2 = client.get(f"/api/v1/sla/tickets/{t2['id']}", headers=headers).json()
        assert sla2["window_minutes"] == 60  # 240 * 0.25

        # 3. Holiday skipping: Add regional holiday for today/tomorrow
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        hol_resp = client.post(
            "/api/v1/sla/holidays",
            json={"region": region_name, "date_value": today_str, "label": "Regional Republic Day"},
            headers=headers,
        )
        assert hol_resp.status_code == 201

        # Re-query SLA for t1 -> Holiday day (1440 mins) added to window
        sla1_after_hol = client.get(f"/api/v1/sla/tickets/{t1['id']}", headers=headers).json()
        assert sla1_after_hol["window_minutes"] == 1440 + 1440  # 2880 mins

    finally:
        db_clean = SessionLocal()
        db_clean.query(RegionCalendar).filter(RegionCalendar.region == region_name).delete(synchronize_session=False)
        db_clean.commit()
        db_clean.close()
        cleanup_records(ticket_ids=ticket_ids, user_ids=user_ids, agency_ids=[agency_id])


def test_ot13_sla_at_risk_and_breached_via_simulation_clock(client: TestClient):
    """OT13: SLA state progresses from on_track (<75%) to at_risk (>=75%) to breached (>=100%) as clock moves."""
    reset_simulation_clock()
    db = SessionLocal()
    agency = Agency(name=f"Agency OT13 {uuid.uuid4().hex[:6]}", region="Europe", country="UK")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    agent = create_test_user("agent")
    user_ids = [agent.id]
    ticket_ids = []

    try:
        login = client.post(
            "/api/v1/auth/login",
            json={"email": agent.email, "password": "test-password-123"},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        # Urgent ticket -> Base SLA = 240 minutes (4 hours)
        t_resp = client.post(
            "/api/v1/tickets",
            json={
                "agency_id": agency.id,
                "tboh": "TBOH-882200",
                "title": "Urgent flight cancellation rebooking",
                "description": "Connecting flight cancelled by carrier.",
                "priority": "urgent",
                "intent": "cancellation",
                "region": "Europe",
            },
            headers=headers,
        )
        ticket = t_resp.json()
        ticket_ids.append(ticket["id"])

        # Initial SLA: Elapsed = 0 mins -> on_track (0%)
        sla_init = client.get(f"/api/v1/sla/tickets/{ticket['id']}", headers=headers).json()
        assert sla_init["state"] == "on_track"
        assert sla_init["window_minutes"] == 240

        # Advance clock by 120 minutes (50% of window elapsed) -> Still on_track
        adv1 = client.post("/api/v1/sla/clock/advance", json={"minutes": 120}, headers=headers)
        assert adv1.status_code == 200
        sla_50 = client.get(f"/api/v1/sla/tickets/{ticket['id']}", headers=headers).json()
        assert sla_50["state"] == "on_track"
        assert sla_50["percent_consumed"] >= 49.0

        # Advance clock by another 65 minutes (185 mins total = 77% of window elapsed) -> AT_RISK (OT13)
        adv2 = client.post("/api/v1/sla/clock/advance", json={"minutes": 65}, headers=headers)
        assert adv2.status_code == 200
        sla_at_risk = client.get(f"/api/v1/sla/tickets/{ticket['id']}", headers=headers).json()
        assert sla_at_risk["state"] == "at_risk"
        assert sla_at_risk["percent_consumed"] >= 75.0

        # Advance clock by another 60 minutes (245 mins total > 100% of window) -> BREACHED (OT13)
        adv3 = client.post("/api/v1/sla/clock/advance", json={"minutes": 60}, headers=headers)
        assert adv3.status_code == 200
        sla_breached = client.get(f"/api/v1/sla/tickets/{ticket['id']}", headers=headers).json()
        assert sla_breached["state"] == "breached"
        assert sla_breached["percent_consumed"] >= 100.0

        # Reset clock -> returns to on_track
        reset_resp = client.post("/api/v1/sla/clock/reset", headers=headers)
        assert reset_resp.status_code == 200
        sla_reset = client.get(f"/api/v1/sla/tickets/{ticket['id']}", headers=headers).json()
        assert sla_reset["state"] == "on_track"

    finally:
        cleanup_records(ticket_ids=ticket_ids, user_ids=user_ids, agency_ids=[agency.id])


def test_ot14_escalation_workflow_and_manager_return(client: TestClient):
    """OT14: Escalate ticket updates owner, queue, status; manager queue; requires reason; return to operations works."""
    reset_simulation_clock()
    db = SessionLocal()
    agency = Agency(name=f"Agency OT14 {uuid.uuid4().hex[:6]}", region="Americas", country="USA")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    agent = create_test_user("agent", regions=["Americas"])
    manager = create_test_user("escalation_manager", regions=["Americas"])
    user_ids = [agent.id, manager.id]
    ticket_ids = []

    try:
        # Agent login
        agent_login = client.post(
            "/api/v1/auth/login",
            json={"email": agent.email, "password": "test-password-123"},
        )
        agent_headers = {"Authorization": f"Bearer {agent_login.json()['access_token']}"}

        # Manager login
        mgr_login = client.post(
            "/api/v1/auth/login",
            json={"email": manager.email, "password": "test-password-123"},
        )
        mgr_headers = {"Authorization": f"Bearer {mgr_login.json()['access_token']}"}

        # Create ticket
        t_resp = client.post(
            "/api/v1/tickets",
            json={
                "agency_id": agency.id,
                "tboh": "TBOH-993344",
                "title": "Hotel denied checkin to VIP group",
                "description": "Supplier refusing to accept confirmed voucher.",
                "priority": "urgent",
                "intent": "check_in_issue",
                "region": "Americas",
            },
            headers=agent_headers,
        )
        ticket = t_resp.json()
        ticket_ids.append(ticket["id"])

        # Assign to agent
        client.post(f"/api/v1/tickets/{ticket['id']}/assign", json={"owner_id": agent.id}, headers=agent_headers)

        # 1. Escalate without reason code -> 422 Validation Error
        bad_esc = client.post(
            f"/api/v1/tickets/{ticket['id']}/escalate",
            json={"reason_code": "", "note": "Missing code"},
            headers=agent_headers,
        )
        assert bad_esc.status_code == 422

        # 2. Escalate with reason code and operational note (OT14)
        esc_resp = client.post(
            f"/api/v1/tickets/{ticket['id']}/escalate",
            json={
                "reason_code": "CHECKIN_IMMINENT",
                "note": "Guests stranded at reception. Immediate hotel manager intervention required.",
                "manager_id": manager.id,
            },
            headers=agent_headers,
        )
        assert esc_resp.status_code == 200, esc_resp.text
        escalated_ticket = esc_resp.json()

        # Status: escalated, queue: escalation, owner: manager
        assert escalated_ticket["status"] == "escalated"
        assert escalated_ticket["owner_id"] == manager.id

        # Verify Escalations list endpoint
        esc_list = client.get("/api/v1/sla/escalations", headers=mgr_headers).json()
        assert len(esc_list) >= 1
        current_esc = next(e for e in esc_list if e["ticket_id"] == ticket["id"])
        assert current_esc["reason_code"] == "CHECKIN_IMMINENT"
        assert current_esc["from_owner_id"] == agent.id
        assert current_esc["manager_id"] == manager.id

        # Verify escalation queue feed (OT08 / Phase 5)
        queues_feed = client.get("/api/v1/queues", headers=mgr_headers).json()
        assert "escalation" in queues_feed
        assert any(t["id"] == ticket["id"] for t in queues_feed["escalation"])

        # Verify Timeline event
        tl = client.get(f"/api/v1/tickets/{ticket['id']}/timeline", headers=agent_headers).json()
        assert any(e["type"] == "ticket.escalated" for e in tl)

        # 3. Manager Returns Ticket to Operations (OT14)
        return_resp = client.post(
            f"/api/v1/tickets/{ticket['id']}/escalation/return",
            json={"note": "Confirmed guest suite with hotel GM. Handing back to operations."},
            headers=mgr_headers,
        )
        assert return_resp.status_code == 200
        returned_ticket = return_resp.json()

        # Status restored to open, owner restored to agent
        assert returned_ticket["status"] == "open"
        assert returned_ticket["owner_id"] == agent.id

        # Verify timeline event recorded
        tl_after = client.get(f"/api/v1/tickets/{ticket['id']}/timeline", headers=agent_headers).json()
        assert any(e["type"] == "ticket.escalation_returned" for e in tl_after)

    finally:
        cleanup_records(ticket_ids=ticket_ids, user_ids=user_ids, agency_ids=[agency.id])


def test_sla_scheduler_job_recalculates_open_tickets():
    """Phase 2B: Background SLA scheduler job recalculates open tickets cleanly."""
    from opsdesk.backend.app.sla.scheduler import run_sla_scheduler_once

    reset_simulation_clock()
    db = SessionLocal()
    agency = Agency(name=f"Sched Agency {uuid.uuid4().hex[:6]}", region="Europe", country="Spain")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    agency_id = agency.id
    req = create_test_user("requester", agency_id)

    ticket = Ticket(
        ref=f"OPS-SCH-{uuid.uuid4().hex[:6]}",
        agency_id=agency_id,
        requester_id=req.id,
        tboh="TBOH-881122",
        title="Scheduler verification ticket",
        description="Verify scheduled SLA recalculation runs cleanly.",
        priority="urgent",
        intent="check_in_issue",
        status="open",
        queue="triage",
        region="Europe",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    ticket_id = ticket.id
    db.close()

    try:
        updated_count = run_sla_scheduler_once()
        assert updated_count >= 1
        verify_db = SessionLocal()
        sla_row = verify_db.query(SlaState).filter(SlaState.ticket_id == ticket_id).first()
        assert sla_row is not None
        assert sla_row.state in {"on_track", "at_risk", "breached", "paused"}
        verify_db.close()
    finally:
        cleanup_records(ticket_ids=[ticket_id], user_ids=[req.id], agency_ids=[agency_id])
