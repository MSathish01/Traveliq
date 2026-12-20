import uuid
from datetime import datetime, timedelta, timezone

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    RoutingDecision,
    Ticket,
    TicketLink,
    TimelineEvent,
    User,
    UserSession,
)


def create_test_user(
    role: str,
    agency_id: str | None = None,
    regions: list[str] | None = None,
    skills: list[str] | None = None,
    availability: str = "online",
    capacity: int = 6,
) -> User:
    db = SessionLocal()
    user = User(
        name=f"{role.title()} {uuid.uuid4().hex[:6]}",
        email=f"{role}-{uuid.uuid4().hex}@example.test",
        password_hash=hash_password("test-password-123"),
        role=role,
        agency_id=agency_id,
        regions=regions or ["South-East Asia"],
        skills=skills or ["refund", "cancellation"],
        availability=availability,
        capacity=capacity,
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
    db = SessionLocal()
    try:
        t_ids = ticket_ids or []
        u_ids = user_ids or []
        a_ids = agency_ids or []
        if t_ids:
            db.query(RoutingDecision).filter(RoutingDecision.ticket_id.in_(t_ids)).delete(synchronize_session=False)
            db.query(TicketLink).filter((TicketLink.ticket_id.in_(t_ids)) | (TicketLink.linked_ticket_id.in_(t_ids))).delete(synchronize_session=False)
            db.query(TimelineEvent).filter(TimelineEvent.ticket_id.in_(t_ids)).delete(synchronize_session=False)
            db.query(AuditEvent).filter(AuditEvent.object_id.in_(t_ids)).delete(synchronize_session=False)
            db.query(Ticket).filter(Ticket.id.in_(t_ids)).delete(synchronize_session=False)
        if u_ids:
            db.query(AuditEvent).filter(AuditEvent.actor_id.in_(u_ids)).delete(synchronize_session=False)
            db.query(UserSession).filter(UserSession.user_id.in_(u_ids)).delete(synchronize_session=False)
            db.query(User).filter(User.id.in_(u_ids)).delete(synchronize_session=False)
        if a_ids:
            db.query(Agency).filter(Agency.id.in_(a_ids)).delete(synchronize_session=False)
        db.commit()
    finally:
        db.close()


def test_ot06_routing_scorer_and_reasons(client):
    """OT06: Routing scorer uses region, availability, capacity, skill; reason stored; deterministic."""
    db = SessionLocal()
    unique_region = f"SE-Asia-{uuid.uuid4().hex[:6]}"
    agency = Agency(name=f"Agency Routing {uuid.uuid4().hex}", region=unique_region, country="SG", tier="gold")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    lead = create_test_user("lead", agency.id)
    # Agent 1: Unique Region match, online, refund skill, high capacity
    agent_se_asia = create_test_user("agent", agency.id, regions=[unique_region], skills=["refund"], availability="online", capacity=6)
    # Agent 2: Cross region (Europe), online, refund skill
    agent_europe = create_test_user("agent", agency.id, regions=["Europe"], skills=["refund"], availability="online", capacity=6)

    login = client.post("/api/v1/auth/login", json={"email": lead.email, "password": "test-password-123"})
    token = login.json()["access_token"]

    # 1. Create a ticket in unique_region -> Agent 1 should win based on region score (40 pts)
    t1_res = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "TBOH-600001",
            "title": "Refund inquiry for Singapore flight",
            "description": "Flight was cancelled by carrier. Requesting refund.",
            "priority": "normal",
            "intent": "refund",
            "region": unique_region,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert t1_res.status_code == 200, t1_res.text
    t1 = t1_res.json()
    assert t1["owner_id"] == agent_se_asia.id
    assert t1["queue"] == "assigned"
    assert unique_region in t1["routing_reason"]
    assert agent_se_asia.name in t1["routing_reason"]

    # 2. Check routing decision recorded in database
    db = SessionLocal()
    decision = db.query(RoutingDecision).filter(RoutingDecision.ticket_id == t1["id"]).first()
    assert decision is not None
    assert decision.agent_id == agent_se_asia.id
    assert decision.score > 0
    assert f"region {unique_region} match" in decision.reason
    db.close()

    # 3. Test Fallback to Triage when no eligible agents:
    # Set both agents to offline
    client.patch(
        f"/api/v1/routing/agents/{agent_se_asia.id}/availability",
        json={"availability": "offline"},
        headers={"Authorization": f"Bearer {token}"},
    )
    client.patch(
        f"/api/v1/routing/agents/{agent_europe.id}/availability",
        json={"availability": "offline"},
        headers={"Authorization": f"Bearer {token}"},
    )

    no_agent_region = f"NoAgent-{uuid.uuid4().hex[:6]}"
    t2_res = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "TBOH-600002",
            "title": "Hotel booking voucher issue",
            "description": "Missing hotel voucher.",
            "priority": "high",
            "intent": "voucher_confirmation",
            "region": no_agent_region,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert t2_res.status_code == 200
    t2 = t2_res.json()
    assert t2["owner_id"] is None
    assert t2["queue"] == "triage"
    assert "No available agent in region" in t2["routing_reason"]

    # Cleanup
    cleanup_records(ticket_ids=[t1["id"], t2["id"]], user_ids=[lead.id, agent_se_asia.id, agent_europe.id], agency_ids=[agency.id])


def test_ot07_assign_reassign_unassign_with_timeline(client):
    """OT07: Assign, reassign, unassign actions with owner visible and timeline logging."""
    db = SessionLocal()
    agency = Agency(name=f"Agency Assign {uuid.uuid4().hex}", region="Europe", country="DE", tier="gold")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    lead = create_test_user("lead", agency.id)
    agent_a = create_test_user("agent", agency.id, regions=["Europe"])
    agent_b = create_test_user("agent", agency.id, regions=["Europe"])

    login = client.post("/api/v1/auth/login", json={"email": lead.email, "password": "test-password-123"})
    token = login.json()["access_token"]

    # Create unassigned ticket
    t_res = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "owner_id": None,
            "queue": "triage",
            "tboh": "TBOH-700001",
            "title": "Unassigned booking query",
            "description": "Waiting for assignment in queue.",
            "priority": "normal",
            "intent": "other",
            "region": "Europe",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    ticket = t_res.json()
    ticket_id = ticket["id"]

    # Ensure unassigned starting state
    client.post(f"/api/v1/tickets/{ticket_id}/unassign", headers={"Authorization": f"Bearer {token}"})

    # 1. Assign to Agent A
    assign_res = client.post(
        f"/api/v1/tickets/{ticket_id}/assign",
        json={"owner_id": agent_a.id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert assign_res.status_code == 200, assign_res.text
    t_assigned = assign_res.json()
    assert t_assigned["owner_id"] == agent_a.id
    assert t_assigned["owner_name"] == agent_a.name
    assert t_assigned["queue"] == "assigned"

    # 2. Reassign to Agent B
    reassign_res = client.post(
        f"/api/v1/tickets/{ticket_id}/assign",
        json={"owner_id": agent_b.id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert reassign_res.status_code == 200
    t_reassigned = reassign_res.json()
    assert t_reassigned["owner_id"] == agent_b.id
    assert t_reassigned["owner_name"] == agent_b.name

    # 3. Unassign
    unassign_res = client.post(
        f"/api/v1/tickets/{ticket_id}/unassign",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert unassign_res.status_code == 200
    t_unassigned = unassign_res.json()
    assert t_unassigned["owner_id"] is None
    assert t_unassigned["queue"] == "triage"

    # 4. Verify timeline events recorded
    timeline_res = client.get(f"/api/v1/tickets/{ticket_id}/timeline", headers={"Authorization": f"Bearer {token}"})
    assert timeline_res.status_code == 200
    events = timeline_res.json()
    types = [e["type"] for e in events]
    assert "ticket.assigned" in types
    assert "ticket.reassigned" in types
    assert "ticket.unassigned" in types

    # Cleanup
    cleanup_records(ticket_ids=[ticket_id], user_ids=[lead.id, agent_a.id, agent_b.id], agency_ids=[agency.id])


def test_ot08_five_queue_views_and_priority_sorting(client):
    """OT08: 5 queue views (triage, my_queue, by_region, by_intent, linked_cases) and priority ordering."""
    db = SessionLocal()
    agency = Agency(name=f"Agency Queues {uuid.uuid4().hex}", region="Americas", country="US", tier="gold")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    agent = create_test_user("agent", agency.id, regions=["Americas"])
    other_agent = create_test_user("agent", agency.id, regions=["Americas"])

    login = client.post("/api/v1/auth/login", json={"email": agent.email, "password": "test-password-123"})
    token = login.json()["access_token"]

    now = datetime.now(timezone.utc)

    # Ticket 1: Normal priority in Triage (unassigned)
    t1 = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "owner_id": None,
            "tboh": "TBOH-800001",
            "title": "Triage Normal Ticket",
            "description": "Unassigned normal ticket.",
            "priority": "normal",
            "intent": "amendment",
            "region": "Americas",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    # Ticket 2: Urgent priority in Triage (unassigned)
    t2 = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "owner_id": None,
            "tboh": "TBOH-800002",
            "title": "Triage Urgent Ticket",
            "description": "Unassigned urgent emergency.",
            "priority": "urgent",
            "intent": "check_in_issue",
            "region": "Americas",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    # Ticket 3: Assigned to agent (My Queue)
    t3 = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "owner_id": agent.id,
            "tboh": "TBOH-800003",
            "title": "My Queue Ticket",
            "description": "Ticket owned by logged in agent.",
            "priority": "high",
            "intent": "refund",
            "region": "Americas",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    # Ticket 4: Linked to Ticket 3
    t4 = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "owner_id": other_agent.id,
            "tboh": "TBOH-800003",  # Same TBOH -> Auto-links with Ticket 3 (Rule L1)!
            "title": "Linked Case Ticket",
            "description": "Follow-up on same TBOH.",
            "priority": "low",
            "intent": "refund",
            "region": "Americas",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    # Explicitly unassign T1 and T2 to ensure they are in Triage queue
    client.post(f"/api/v1/tickets/{t1['id']}/unassign", headers={"Authorization": f"Bearer {token}"})
    client.post(f"/api/v1/tickets/{t2['id']}/unassign", headers={"Authorization": f"Bearer {token}"})

    # Fetch 5 Queues
    queues_res = client.get("/api/v1/queues", headers={"Authorization": f"Bearer {token}"})
    assert queues_res.status_code == 200, queues_res.text
    queues = queues_res.json()

    # Check 5 tabs present
    assert "triage" in queues
    assert "my_queue" in queues
    assert "by_region" in queues
    assert "by_intent" in queues
    assert "linked_cases" in queues

    # 1. Triage queue checks & Priority Ordering (Urgent before Normal)
    triage_ids = [t["id"] for t in queues["triage"]]
    assert t1["id"] in triage_ids
    assert t2["id"] in triage_ids
    idx_t1 = triage_ids.index(t1["id"])
    idx_t2 = triage_ids.index(t2["id"])
    assert idx_t2 < idx_t1, "Urgent priority ticket must appear before Normal priority ticket in queue ordering"

    # 2. My Queue checks
    my_queue_ids = [t["id"] for t in queues["my_queue"]]
    assert t3["id"] in my_queue_ids
    assert t1["id"] not in my_queue_ids

    # 3. Linked Cases queue checks
    linked_ids = [t["id"] for t in queues["linked_cases"]]
    assert t3["id"] in linked_ids
    assert t4["id"] in linked_ids

    # Cleanup
    cleanup_records(ticket_ids=[t1["id"], t2["id"], t3["id"], t4["id"]], user_ids=[agent.id, other_agent.id], agency_ids=[agency.id])


def test_agent_workload_view_and_isolation(client):
    """Phase 2D: Agent workload endpoint returns DB-computed active loads and blocks requesters."""
    db = SessionLocal()
    agency = Agency(name=f"Workload Agency {uuid.uuid4().hex[:6]}", region="Europe", country="UK")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    lead = create_test_user("lead", agency.id)
    requester = create_test_user("requester", agency.id)
    agent = create_test_user("agent", agency.id, regions=["Europe"], skills=["refund"], availability="online", capacity=5)

    lead_token = client.post("/api/v1/auth/login", json={"email": lead.email, "password": "test-password-123"}).json()["access_token"]
    req_token = client.post("/api/v1/auth/login", json={"email": requester.email, "password": "test-password-123"}).json()["access_token"]

    # Requester must be forbidden
    forbidden = client.get("/api/v1/routing/workload", headers={"Authorization": f"Bearer {req_token}"})
    assert forbidden.status_code == 403

    # Create a ticket assigned to the agent
    t = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "TBOH-770001",
            "title": "Workload check ticket",
            "description": "Verify active load increments for assigned agent.",
            "priority": "normal",
            "intent": "refund",
            "region": "Europe",
        },
        headers={"Authorization": f"Bearer {lead_token}"},
    ).json()
    client.post(
        f"/api/v1/tickets/{t['id']}/assign",
        json={"owner_id": agent.id, "reason": "Manual workload test assignment"},
        headers={"Authorization": f"Bearer {lead_token}"},
    )

    res = client.get("/api/v1/routing/workload", headers={"Authorization": f"Bearer {lead_token}"})
    assert res.status_code == 200, res.text
    rows = res.json()
    matched = [r for r in rows if r["id"] == agent.id]
    assert len(matched) == 1
    assert matched[0]["active_tickets"] >= 1
    assert matched[0]["capacity"] == 5
    assert matched[0]["utilization_pct"] >= 20.0

    cleanup_records(ticket_ids=[t["id"]], user_ids=[lead.id, requester.id, agent.id], agency_ids=[agency.id])
