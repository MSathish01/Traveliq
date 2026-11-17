import uuid

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import Agency, AuditEvent, Ticket, User, UserSession


def create_user(role: str, agency_id: str | None = None) -> User:
    db = SessionLocal()
    user = User(
        name=f"Auth Test {role.title()}",
        email=f"{role}-{uuid.uuid4().hex}@example.test",
        password_hash=hash_password("test-password-123"),
        role=role,
        agency_id=agency_id,
        regions=["Test"],
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.expunge(user)
    db.close()
    return user


def test_login_me_and_logout(client):
    user = create_user("agent")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": user.email, "password": "test-password-123"},
    )

    assert response.status_code == 200
    token = response.json()["access_token"]
    assert response.json()["user"]["role"] == "agent"
    assert "password_hash" not in response.json()["user"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["id"] == user.id

    logout = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert logout.status_code == 204
    assert client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    ).status_code == 401

    db = SessionLocal()
    try:
        assert db.query(UserSession).filter(UserSession.user_id == user.id).count() == 1
        assert db.query(AuditEvent).filter(AuditEvent.actor_id == user.id).count() >= 2
        db.query(UserSession).filter(UserSession.user_id == user.id).delete()
        db.query(AuditEvent).filter(AuditEvent.actor_id == user.id).delete()
        db.query(User).filter(User.id == user.id).delete()
        db.commit()
    finally:
        db.close()


def test_requester_cannot_list_internal_users(client):
    db = SessionLocal()
    agency = Agency(
        name=f"Test Agency {uuid.uuid4().hex}",
        region="Test",
        country="Test",
        tier="standard",
    )
    db.add(agency)
    db.commit()
    db.refresh(agency)
    agency_id = agency.id
    db.close()

    user = create_user("requester", agency_id)
    login = client.post(
        "/api/v1/auth/login",
        json={"email": user.email, "password": "test-password-123"},
    )
    token = login.json()["access_token"]
    response = client.get("/api/v1/users", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403

    db = SessionLocal()
    try:
        db.query(UserSession).filter(UserSession.user_id == user.id).delete()
        db.query(AuditEvent).filter(AuditEvent.actor_id == user.id).delete()
        db.query(User).filter(User.id == user.id).delete()
        db.query(Agency).filter(Agency.id == agency_id).delete()
        db.commit()
    finally:
        db.close()


def test_login_rejects_bad_password(client):
    user = create_user("agent")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": user.email, "password": "incorrect-password"},
    )
    assert response.status_code == 401

    db = SessionLocal()
    try:
        db.query(AuditEvent).filter(AuditEvent.actor_id == user.id).delete()
        db.query(User).filter(User.id == user.id).delete()
        db.commit()
    finally:
        db.close()


def test_requester_agency_isolation_ot19(client):
    db = SessionLocal()
    agency_a = Agency(name=f"Agency A {uuid.uuid4().hex}", region="South-East Asia", country="SG", tier="gold")
    agency_b = Agency(name=f"Agency B {uuid.uuid4().hex}", region="Europe", country="FR", tier="standard")
    db.add_all([agency_a, agency_b])
    db.commit()
    db.refresh(agency_a)
    db.refresh(agency_b)
    agency_a_id = agency_a.id
    agency_b_id = agency_b.id

    requester_a = create_user("requester", agency_a_id)
    requester_b = create_user("requester", agency_b_id)

    # Create ticket for Agency A
    ticket_a = Ticket(
        ref=f"OPS-ISO-{uuid.uuid4().hex[:6].upper()}",
        agency_id=agency_a_id,
        requester_id=requester_a.id,
        tboh="TBOH-100245",
        title="Agency A Booking issue",
        description="Confidential booking details for agency A.",
        priority="high",
        intent="refund",
        region="South-East Asia",
        status="new",
        queue="triage",
    )
    db.add(ticket_a)
    db.commit()
    db.refresh(ticket_a)
    ticket_a_id = ticket_a.id
    db.close()

    # Login as Requester A -> can read Ticket A
    login_a = client.post("/api/v1/auth/login", json={"email": requester_a.email, "password": "test-password-123"})
    assert login_a.status_code == 200
    token_a = login_a.json()["access_token"]

    res_a = client.get(f"/api/v1/tickets/{ticket_a_id}", headers={"Authorization": f"Bearer {token_a}"})
    assert res_a.status_code == 200
    assert res_a.json()["id"] == ticket_a_id

    # Login as Requester B (Agency B) -> attempt to read Ticket A (Agency A) -> MUST BE 403 Forbidden
    login_b = client.post("/api/v1/auth/login", json={"email": requester_b.email, "password": "test-password-123"})
    assert login_b.status_code == 200
    token_b = login_b.json()["access_token"]

    res_b = client.get(f"/api/v1/tickets/{ticket_a_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert res_b.status_code == 403, "Requester B must be forbidden from accessing Agency A's ticket"
    assert res_b.json()["error"]["code"] == "FORBIDDEN"

    # Requester B listing tickets -> Ticket A must NOT appear in the results
    list_b = client.get("/api/v1/tickets", headers={"Authorization": f"Bearer {token_b}"})
    assert list_b.status_code == 200
    b_ticket_ids = [t["id"] for t in list_b.json()]
    assert ticket_a_id not in b_ticket_ids

    # Cleanup
    db = SessionLocal()
    try:
        db.query(UserSession).filter(UserSession.user_id.in_([requester_a.id, requester_b.id])).delete()
        db.query(AuditEvent).filter(AuditEvent.actor_id.in_([requester_a.id, requester_b.id])).delete()
        db.query(Ticket).filter(Ticket.id == ticket_a_id).delete()
        db.query(User).filter(User.id.in_([requester_a.id, requester_b.id])).delete()
        db.query(Agency).filter(Agency.id.in_([agency_a_id, agency_b_id])).delete()
        db.commit()
    finally:
        db.close()
