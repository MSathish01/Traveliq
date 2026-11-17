import uuid
from datetime import datetime, timedelta, timezone

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    Ticket,
    TicketLink,
    TimelineEvent,
    User,
    UserSession,
)


def create_user(role: str, agency_id: str | None = None) -> User:
    db = SessionLocal()
    user = User(
        name=f"{role.title()} User",
        email=f"{role}-{uuid.uuid4().hex}@example.test",
        password_hash=hash_password("test-password-123"),
        role=role,
        agency_id=agency_id,
        regions=["South-East Asia"],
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


def test_ot01_create_ticket_with_all_fields_and_validation(client):
    """OT01: Create tickets with title, description, agency, TBOH, priority, intent, check-in, LCD."""
    db = SessionLocal()
    agency = Agency(name=f"Agency OT01 {uuid.uuid4().hex}", region="South-East Asia", country="SG", tier="gold")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    requester = create_user("requester", agency.id)
    agent = create_user("agent", agency.id)

    login = client.post("/api/v1/auth/login", json={"email": agent.email, "password": "test-password-123"})
    token = login.json()["access_token"]

    # 1. Invalid TBOH format returns 400
    bad_tboh_res = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "INVALID_TBOH_123",
            "title": "Refund query",
            "description": "Customer needs a refund.",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert bad_tboh_res.status_code == 400
    assert "Invalid TBOH format" in bad_tboh_res.text

    # 2. Valid creation with all fields
    now = datetime.now(timezone.utc)
    check_in = (now + timedelta(days=10)).isoformat()
    lcd = (now + timedelta(days=5)).isoformat()

    create_res = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "requester_id": requester.id,
            "tboh": "TBOH-100245",
            "title": "Refund requested for cancelled booking",
            "description": "Guest booking was cancelled by airline. Refund needed.",
            "priority": "high",
            "intent": "refund",
            "check_in_at": check_in,
            "lcd_at": lcd,
            "region": "South-East Asia",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert create_res.status_code == 200, create_res.text
    ticket = create_res.json()
    assert ticket["ref"].startswith("OPS-")
    assert ticket["tboh"] == "TBOH-100245"
    assert ticket["priority"] == "high"
    assert ticket["intent"] == "refund"
    assert ticket["intent_source"] == "manual"
    assert ticket["status"] == "new"
    assert ticket["check_in_at"] is not None
    assert ticket["lcd_at"] is not None

    # Cleanup
    cleanup_records(ticket_ids=[ticket["id"]], user_ids=[requester.id, agent.id], agency_ids=[agency.id])


def test_ot02_status_flow_and_activity_timeline(client):
    """OT02: Status flow New -> Open -> Pending -> Escalated -> Resolved -> Closed, with timeline events."""
    db = SessionLocal()
    agency = Agency(name=f"Agency OT02 {uuid.uuid4().hex}", region="Europe", country="FR", tier="standard")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    agent = create_user("agent", agency.id)
    login = client.post("/api/v1/auth/login", json={"email": agent.email, "password": "test-password-123"})
    token = login.json()["access_token"]

    # Create ticket in 'new' status
    ticket = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "TBOH-200101",
            "title": "Inventory sync problem",
            "description": "Room rate mismatch between supplier and platform.",
            "priority": "normal",
            "intent": "inventory_sync",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    ticket_id = ticket["id"]

    # 1. Invalid jump: 'new' -> 'resolved' must fail (409 Conflict)
    bad_jump = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "resolved"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert bad_jump.status_code == 409
    assert "Invalid status transition" in bad_jump.text

    # 2. Valid transition: 'new' -> 'open'
    step1 = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "open"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert step1.status_code == 200
    assert step1.json()["status"] == "open"

    # 3. Valid transition: 'open' -> 'pending'
    step2 = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "pending"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert step2.status_code == 200
    assert step2.json()["status"] == "pending"

    # 4. Valid transition: 'pending' -> 'escalated'
    step3 = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "escalated"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert step3.status_code == 200
    assert step3.json()["status"] == "escalated"

    # 5. Valid transition: 'escalated' -> 'resolved'
    step4 = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "resolved"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert step4.status_code == 200
    assert step4.json()["status"] == "resolved"

    # 6. Valid transition: 'resolved' -> 'closed'
    step5 = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "closed"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert step5.status_code == 200
    assert step5.json()["status"] == "closed"
    assert step5.json()["closed_at"] is not None

    # 7. Closed ticket cannot transition to anything
    closed_jump = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "open"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert closed_jump.status_code == 409

    # 8. Activity Timeline verification
    timeline_res = client.get(
        f"/api/v1/tickets/{ticket_id}/timeline",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert timeline_res.status_code == 200
    events = timeline_res.json()
    assert len(events) >= 6
    types = [e["type"] for e in events]
    assert "ticket.created" in types
    assert "ticket.status_changed" in types

    # Cleanup
    cleanup_records(ticket_ids=[ticket_id], user_ids=[agent.id], agency_ids=[agency.id])


def test_ot03_ot04_linking_rules_and_manual_linking(client):
    """OT03 & OT04: Rule L1 (same TBOH auto-linked), Rule L2 (same agency & intent within 30d auto-linked),
    Rule L3 (same agency diff intent within 7d suggested), manual link and unlink with timeline."""
    db = SessionLocal()
    agency = Agency(name=f"Agency OT03 {uuid.uuid4().hex}", region="Middle East", country="UAE", tier="gold")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    agent = create_user("agent", agency.id)
    login = client.post("/api/v1/auth/login", json={"email": agent.email, "password": "test-password-123"})
    token = login.json()["access_token"]

    # Create Ticket 1
    t1 = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "TBOH-888001",
            "title": "Refund initial contact",
            "description": "Customer asked about refund on booking.",
            "priority": "normal",
            "intent": "refund",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    # Create Ticket 2 with SAME TBOH (Rule L1 trigger)
    t2 = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "TBOH-888001",
            "title": "Refund second contact",
            "description": "Customer says refund still not received.",
            "priority": "high",
            "intent": "refund",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    # Verify OT03: Ticket 2 must be auto-linked to Ticket 1 via Rule L1
    links_res = client.get(f"/api/v1/tickets/{t2['id']}/links", headers={"Authorization": f"Bearer {token}"})
    assert links_res.status_code == 200
    links = links_res.json()
    assert len(links) >= 1
    l1_link = next(l for l in links if l["linked_ticket_id"] == t1["id"])
    assert l1_link["rule"] == "L1"
    assert l1_link["strength"] == "strong"
    assert l1_link["linked_ref"] == t1["ref"]

    # Create Ticket 3 with different TBOH, but same agency & same intent (Rule L2 trigger)
    t3 = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "TBOH-888002",
            "title": "Another refund inquiry",
            "description": "Different booking refund request.",
            "priority": "normal",
            "intent": "refund",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    # Verify Rule L2 auto-link on Ticket 3
    links_t3 = client.get(f"/api/v1/tickets/{t3['id']}/links", headers={"Authorization": f"Bearer {token}"}).json()
    l2_links = [l for l in links_t3 if l["rule"] == "L2"]
    assert len(l2_links) >= 1
    assert l2_links[0]["strength"] == "medium"

    # Create Ticket 4 with same agency but different intent (Rule L3 trigger)
    t4 = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "TBOH-888003",
            "title": "Special meal request",
            "description": "Vegetarian meal requested for flight.",
            "priority": "low",
            "intent": "special_request",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    # Verify Rule L3: NOT auto-linked, but appears in suggested-links
    suggested = client.get(
        f"/api/v1/tickets/{t4['id']}/suggested-links",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    assert len(suggested) >= 1
    l3_cand = next((s for s in suggested if s["rule"] == "L3"), None)
    assert l3_cand is not None
    assert l3_cand["strength"] == "weak"

    # Verify manual linking of Ticket 4 to Ticket 1
    manual_res = client.post(
        f"/api/v1/tickets/{t4['id']}/links",
        json={"linked_ticket_id": t1["id"], "rule": "manual", "strength": "medium"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert manual_res.status_code == 200
    link_id = manual_res.json()["link_id"]

    # Verify manual unlink
    unlink_res = client.delete(
        f"/api/v1/tickets/{t4['id']}/links/{link_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert unlink_res.status_code == 204

    # Verify timeline recorded ticket.unlinked
    t4_timeline = client.get(f"/api/v1/tickets/{t4['id']}/timeline", headers={"Authorization": f"Bearer {token}"}).json()
    unlinked_events = [e for e in t4_timeline if e["type"] == "ticket.unlinked"]
    assert len(unlinked_events) >= 1

    # Cleanup
    cleanup_records(ticket_ids=[t1["id"], t2["id"], t3["id"], t4["id"]], user_ids=[agent.id], agency_ids=[agency.id])


def test_ot05_intent_taxonomy_and_auto_suggest(client):
    """OT05: Intent taxonomy and auto-suggestion with confidence scoring and manual override."""
    # 1. Clear refund signal -> should suggest refund with confidence >= 0.50
    res1 = client.post(
        "/api/v1/intents/suggest",
        json={
            "title": "Refund requested for cancelled flight",
            "description": "Money back not credited after cancellation charge was waived.",
        },
    )
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["intent"] == "refund"
    assert data1["confidence"] >= 0.50
    assert not data1["is_uncertain"]

    # 2. Check-in emergency signal
    res2 = client.post(
        "/api/v1/intents/suggest",
        json={
            "title": "Guest at hotel check-in refused",
            "description": "Reception refused entry, says hotel denies booking.",
        },
    )
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["intent"] == "check_in_issue"
    assert data2["confidence"] >= 0.50

    # 3. Ambiguous text -> confidence < 0.50 -> intent is 'other' and is_uncertain is True
    res3 = client.post(
        "/api/v1/intents/suggest",
        json={
            "title": "Hello inquiry",
            "description": "General question regarding travel experience.",
        },
    )
    assert res3.status_code == 200
    data3 = res3.json()
    assert data3["intent"] == "other"
    assert data3["is_uncertain"] is True
