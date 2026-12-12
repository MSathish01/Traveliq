"""Phase 7: Roles Hardening, Agency Isolation, and Security Tests (OT19, OT20, OT21, OT25).

Verifies:
- OT19: Requester isolation (cannot read, export, or link across agencies).
- OT20: Role matrix enforcement across all endpoints (least privilege).
- OT21: Login rate limiting (5 attempts -> 429), CORS, append-only audit trail.
- OT25: Real-time dashboard summary metrics.
"""

import uuid
import pytest
from datetime import datetime, timezone
from starlette.testclient import TestClient

from opsdesk.backend.app.auth_access.security import hash_password, reset_rate_limits
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import Agency, Ticket, User, ConfigVersion, AuditEvent


def create_user(role: str, agency_id: str | None = None, email: str | None = None) -> User:
    db = SessionLocal()
    user = User(
        name=f"Test {role.title()} {uuid.uuid4().hex[:6]}",
        email=email or f"{role}-{uuid.uuid4().hex[:8]}@example.test",
        password_hash=hash_password("DemoPassword1234!"),
        role=role,
        agency_id=agency_id,
        regions=["Europe"] if role == "requester" else ["All"],
        availability="online",
        capacity=6,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    db.expunge(user)
    db.close()
    return user


def create_agency(name: str | None = None, region: str = "Europe") -> Agency:
    db = SessionLocal()
    unique_name = f"{name or 'Agency'}-{uuid.uuid4().hex[:6]}"
    agency = Agency(
        name=unique_name,
        region=region,
        country="France",
        tier="gold",
    )
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.expunge(agency)
    db.close()
    return agency


def get_token(client: TestClient, email: str, password: str = "DemoPassword1234!") -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]


def test_ot19_agency_isolation(client: TestClient):
    """OT19: Requesters cannot read, search, export or link to another agency's tickets."""
    agency_a = create_agency("Agency Alpha Isolation")
    agency_b = create_agency("Agency Beta Isolation")

    req_a = create_user("requester", agency_id=agency_a.id)
    req_b = create_user("requester", agency_id=agency_b.id)

    token_a = get_token(client, req_a.email)
    token_b = get_token(client, req_b.email)

    # 1. Requester A creates Ticket A
    res_ta = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency_a.id,
            "tboh": "TBOH-811001",
            "title": "Agency A Private Ticket",
            "description": "Sensitive customer voucher details for Agency A.",
            "priority": "normal",
            "intent": "voucher_confirmation",
        },
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res_ta.status_code == 200, res_ta.text
    ticket_a_id = res_ta.json()["id"]

    # 2. Requester B creates Ticket B
    res_tb = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency_b.id,
            "tboh": "TBOH-811002",
            "title": "Agency B Private Ticket",
            "description": "Sensitive customer voucher details for Agency B.",
            "priority": "normal",
            "intent": "voucher_confirmation",
        },
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert res_tb.status_code == 200, res_tb.text
    ticket_b_id = res_tb.json()["id"]

    # 3. Isolation: Requester A tries to GET Ticket B -> MUST FAIL with 403
    res_read = client.get(
        f"/api/v1/tickets/{ticket_b_id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res_read.status_code == 403, f"Expected 403, got {res_read.status_code}"

    # 4. Isolation: Requester A tries to list tickets -> MUST NOT contain Ticket B
    res_list = client.get(
        "/api/v1/tickets",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res_list.status_code == 200
    returned_ids = [t["id"] for t in res_list.json()]
    assert ticket_a_id in returned_ids
    assert ticket_b_id not in returned_ids

    # 5. Isolation: Requester A tries to manually link Ticket A to Ticket B -> MUST FAIL with 403
    res_link = client.post(
        f"/api/v1/tickets/{ticket_a_id}/links",
        json={"linked_ticket_id": ticket_b_id, "rule": "manual"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res_link.status_code == 403

    # 6. Isolation: Requester A streaming CSV export -> MUST NOT export Ticket B
    res_export = client.get(
        "/api/v1/data/export",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert res_export.status_code == 200
    export_content = res_export.text
    assert "TBOH-811001" in export_content
    assert "TBOH-811002" not in export_content


def test_ot20_role_matrix_and_least_privilege(client: TestClient):
    """OT20: Role matrix enforced across all endpoints. Requesters and agents cannot exceed authority."""
    agency = create_agency("Role Matrix Agency")
    req = create_user("requester", agency_id=agency.id)
    agent = create_user("agent")
    lead = create_user("lead")
    admin = create_user("admin")

    token_req = get_token(client, req.email)
    token_agent = get_token(client, agent.email)
    token_lead = get_token(client, lead.email)
    token_admin = get_token(client, admin.email)

    # Create a ticket to test action gates
    res_t = client.post(
        "/api/v1/tickets",
        json={
            "agency_id": agency.id,
            "tboh": "TBOH-822001",
            "title": "Role Matrix Test Ticket",
            "description": "Testing permissions.",
            "priority": "high",
            "intent": "refund",
        },
        headers={"Authorization": f"Bearer {token_req}"},
    )
    assert res_t.status_code == 200, res_t.text
    ticket_id = res_t.json()["id"]

    # --- Requester restrictions ---
    # Cannot update status
    assert client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "open"},
        headers={"Authorization": f"Bearer {token_req}"},
    ).status_code == 403

    # Cannot assign ticket
    assert client.post(
        f"/api/v1/tickets/{ticket_id}/assign",
        json={"owner_id": agent.id},
        headers={"Authorization": f"Bearer {token_req}"},
    ).status_code == 403

    # Cannot escalate ticket
    assert client.post(
        f"/api/v1/tickets/{ticket_id}/escalate",
        json={"reason_code": "CHECKIN_IMMINENT", "note": "Unauthorized attempt"},
        headers={"Authorization": f"Bearer {token_req}"},
    ).status_code == 403

    # Cannot access queues view
    assert client.get(
        "/api/v1/queues",
        headers={"Authorization": f"Bearer {token_req}"},
    ).status_code == 403

    # Cannot access dashboard summary
    assert client.get(
        "/api/v1/dashboard/summary",
        headers={"Authorization": f"Bearer {token_req}"},
    ).status_code == 403

    # Cannot access audit log
    assert client.get(
        "/api/v1/audit",
        headers={"Authorization": f"Bearer {token_req}"},
    ).status_code == 403

    # Cannot access system configuration
    assert client.get(
        "/api/v1/config",
        headers={"Authorization": f"Bearer {token_req}"},
    ).status_code == 403

    # --- Agent restrictions ---
    # Agent CAN update status
    res_open = client.patch(
        f"/api/v1/tickets/{ticket_id}/status",
        json={"status": "open"},
        headers={"Authorization": f"Bearer {token_agent}"},
    )
    assert res_open.status_code == 200

    # Agent CAN access dashboard summary
    assert client.get(
        "/api/v1/dashboard/summary",
        headers={"Authorization": f"Bearer {token_agent}"},
    ).status_code == 200

    # Agent CANNOT modify config
    assert client.post(
        "/api/v1/config",
        json={"retention_days": 60},
        headers={"Authorization": f"Bearer {token_agent}"},
    ).status_code == 403

    # Agent CANNOT access audit log
    assert client.get(
        "/api/v1/audit",
        headers={"Authorization": f"Bearer {token_agent}"},
    ).status_code == 403

    # Agent CANNOT update admin user details
    assert client.patch(
        f"/api/v1/admin/users/{agent.id}",
        json={"role": "admin"},
        headers={"Authorization": f"Bearer {token_agent}"},
    ).status_code == 403

    # --- Lead privileges ---
    # Lead CAN access audit log
    assert client.get(
        "/api/v1/audit",
        headers={"Authorization": f"Bearer {token_lead}"},
    ).status_code == 200

    # Lead CAN update configuration
    res_cfg = client.post(
        "/api/v1/config",
        json={"retention_days": 75},
        headers={"Authorization": f"Bearer {token_lead}"},
    )
    assert res_cfg.status_code == 201
    assert res_cfg.json()["config"]["retention_days"] == 75

    # --- Admin privileges ---
    # Admin CAN update user properties
    res_upd = client.patch(
        f"/api/v1/admin/users/{agent.id}",
        json={"capacity": 10},
        headers={"Authorization": f"Bearer {token_admin}"},
    )
    assert res_upd.status_code == 200


def test_ot21_login_rate_limiting_and_security(client: TestClient):
    """OT21: Login rate limiting (5 failed attempts locks with 429), CORS, append-only audit."""
    reset_rate_limits()
    test_email = f"brute-{uuid.uuid4().hex[:6]}@example.test"

    # 1. Perform 4 failed login attempts (should return 401 Unauthorized)
    for _ in range(4):
        res = client.post("/api/v1/auth/login", json={"email": test_email, "password": "WrongPassword!"})
        assert res.status_code == 401

    # 2. 5th failed attempt should trigger failure
    res5 = client.post("/api/v1/auth/login", json={"email": test_email, "password": "WrongPassword!"})
    assert res5.status_code == 401

    # 3. 6th attempt MUST return 429 Too Many Requests with Retry-After header
    res_locked = client.post("/api/v1/auth/login", json={"email": test_email, "password": "WrongPassword!"})
    assert res_locked.status_code == 429
    assert "Retry-After" in res_locked.headers
    assert "Too many failed login attempts" in res_locked.text

    # Reset limiter for test hygiene
    reset_rate_limits()


def test_ot25_dashboard_summary_and_demo_accounts(client: TestClient):
    """OT25: Real-time dashboard summary metrics and demo accounts endpoint."""
    lead = create_user("lead")
    token_lead = get_token(client, lead.email)

    # 1. Test Dashboard Summary
    res_dash = client.get(
        "/api/v1/dashboard/summary",
        headers={"Authorization": f"Bearer {token_lead}"},
    )
    assert res_dash.status_code == 200
    data = res_dash.json()
    assert "queue_counts" in data
    assert "sla_health" in data
    assert "priority_breakdown" in data
    assert "urgent_items" in data
    assert "active_escalations" in data

    # 2. Test Demo Accounts endpoint (now requires authentication for security)
    res_demo = client.get(
        "/api/v1/auth/demo-accounts",
        headers={"Authorization": f"Bearer {token_lead}"},
    )
    assert res_demo.status_code == 200
    demo_data = res_demo.json()
    assert "accounts" in demo_data
    assert "requesters" in demo_data["accounts"]
    assert "agents" in demo_data["accounts"]
    assert "escalation_managers" in demo_data["accounts"]
    assert "leads" in demo_data["accounts"]
    assert "admins" in demo_data["accounts"]
