import uuid

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import Agency, AuditEvent, User, UserSession


def create_user(role: str, agency_id: str | None = None) -> User:
    db = SessionLocal()
    user = User(
        name="Auth Test User",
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
        db.query(User).filter(User.id == user.id).delete()
        db.commit()
    finally:
        db.close()
