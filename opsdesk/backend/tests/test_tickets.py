import uuid

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import Agency, Ticket, User, UserSession, AuditEvent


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


def test_ticket_crud_and_status_flow(client):
    db = SessionLocal()
    agency = Agency(name=f"Agency {uuid.uuid4().hex}", region="South-East Asia", country="SG", tier="gold")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    requester = create_user("requester", agency.id)
    agent = create_user("agent", agency.id)

    login = client.post(
        "/api/v1/auth/login",
        json={"email": agent.email, "password": "test-password-123"},
    )
    token = login.json()["access_token"]

    response = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "requester_id": requester.id,
            "tboh": "TBOH-100245",
            "title": "Refund request",
            "description": "Customer wants a refund for a canceled trip.",
            "priority": "high",
            "intent": "refund",
            "region": "South-East Asia",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "new"
    assert data["ref"].startswith("OPS-")

    list_response = client.get("/api/v1/tickets", headers={"Authorization": f"Bearer {token}"})
    assert list_response.status_code == 200
    assert len(list_response.json()) >= 1

    update_response = client.patch(
        f"/api/v1/tickets/{data['id']}/status",
        json={"status": "open", "actor_id": agent.id},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert update_response.status_code == 200, update_response.text
    assert update_response.json()["status"] == "open"

    db = SessionLocal()
    try:
        db.query(UserSession).filter(UserSession.user_id == agent.id).delete()
        db.query(AuditEvent).filter(AuditEvent.actor_id == agent.id).delete()
        db.query(Ticket).filter(Ticket.requester_id == requester.id).delete()
        db.query(User).filter(User.id == requester.id).delete()
        db.query(User).filter(User.id == agent.id).delete()
        db.query(Agency).filter(Agency.id == agency.id).delete()
        db.commit()
    finally:
        db.close()


def test_ticket_link_and_access_control(client):
    db = SessionLocal()
    agency = Agency(name=f"Agency2 {uuid.uuid4().hex}", region="Europe", country="FR", tier="gold")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    requester = create_user("requester", agency.id)
    agent = create_user("agent", agency.id)
    second_requester = create_user("requester", agency.id)

    login = client.post(
        "/api/v1/auth/login",
        json={"email": agent.email, "password": "test-password-123"},
    )
    token = login.json()["access_token"]

    ticket_one = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "requester_id": requester.id,
            "tboh": "TBOH-200245",
            "title": "Inventory sync issue",
            "description": "Room availability mismatch.",
            "priority": "normal",
            "intent": "inventory_sync",
            "region": "Europe",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    ticket_two = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "requester_id": second_requester.id,
            "tboh": "TBOH-300245",
            "title": "Another inventory issue",
            "description": "Related room mismatch.",
            "priority": "normal",
            "intent": "inventory_sync",
            "region": "Europe",
        },
        headers={"Authorization": f"Bearer {token}"},
    ).json()

    link_response = client.post(
        f"/api/v1/tickets/{ticket_one['id']}/links",
        json={"linked_ticket_id": ticket_two["id"], "rule": "L2", "strength": "medium"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert link_response.status_code == 200
    assert link_response.json()["status"] == "linked"

    requester_login = client.post(
        "/api/v1/auth/login",
        json={"email": requester.email, "password": "test-password-123"},
    )
    requester_token = requester_login.json()["access_token"]
    own_ticket = client.get(f"/api/v1/tickets/{ticket_one['id']}", headers={"Authorization": f"Bearer {requester_token}"})
    assert own_ticket.status_code == 200

    db = SessionLocal()
    try:
        db.query(UserSession).filter(UserSession.user_id == agent.id).delete()
        db.query(UserSession).filter(UserSession.user_id == requester.id).delete()
        db.query(AuditEvent).filter(AuditEvent.actor_id == agent.id).delete()
        db.query(AuditEvent).filter(AuditEvent.actor_id == requester.id).delete()
        db.query(Ticket).filter(Ticket.requester_id.in_([requester.id, second_requester.id])).delete()
        db.query(User).filter(User.id == requester.id).delete()
        db.query(User).filter(User.id == second_requester.id).delete()
        db.query(User).filter(User.id == agent.id).delete()
        db.query(Agency).filter(Agency.id == agency.id).delete()
        db.commit()
    finally:
        db.close()
