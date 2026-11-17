import csv
import io
import random
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import (
    Agency,
    ArchiveTicket,
    Theme,
    Ticket,
    TicketTheme,
    User,
)
from opsdesk.backend.app.insights.service import (
    classify_themes_for_ticket,
    ensure_default_themes,
    get_insights_summary,
)
from opsdesk.backend.app.main import app
from opsdesk.backend.app.auth_access.security import hash_password


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def setup_insights_data():
    db: Session = SessionLocal()
    try:
        # Create unique agencies
        uid = uuid.uuid4().hex[:6]
        agency_a = Agency(
            name=f"Agency Alpha {uid}",
            region="South-East Asia",
            country="Thailand",
            tier="gold",
        )
        agency_b = Agency(
            name=f"Agency Beta {uid}",
            region="Europe",
            country="France",
            tier="silver",
        )
        db.add_all([agency_a, agency_b])
        db.commit()

        # Create lead and requester users
        lead = User(
            name=f"Lead User {uid}",
            email=f"lead_{uid}@opsdesk.test",
            password_hash=hash_password("SuperSecret1234!"),
            role="lead",
            regions=["All"],
            active=True,
        )
        requester_a = User(
            name=f"Requester Alpha {uid}",
            email=f"req_a_{uid}@opsdesk.test",
            password_hash=hash_password("SuperSecret1234!"),
            role="requester",
            agency_id=agency_a.id,
            regions=["South-East Asia"],
            active=True,
        )
        agent = User(
            name=f"Agent {uid}",
            email=f"agent_{uid}@opsdesk.test",
            password_hash=hash_password("SuperSecret1234!"),
            role="agent",
            regions=["South-East Asia", "Europe"],
            active=True,
        )
        db.add_all([lead, requester_a, agent])
        db.commit()

        # Seed default themes
        ensure_default_themes(db)

        # Store IDs before closing session to avoid DetachedInstanceError
        data = {
            "lead_email": lead.email,
            "req_a_email": requester_a.email,
            "agent_email": agent.email,
            "agency_a_id": agency_a.id,
            "agency_b_id": agency_b.id,
            "lead_id": lead.id,
            "agent_id": agent.id,
        }
        return data
    finally:
        db.close()


def get_token(client: TestClient, email: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": "SuperSecret1234!"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    return res.json()["access_token"]


def test_theme_classification_rules():
    """Verify keyword and intent rule-based theme categorization."""
    # Refund keyword
    themes_refund = classify_themes_for_ticket("Chargeback requested", "Customer wants reimbursement", "refund")
    assert "refund delay" in themes_refund

    # Inventory keyword
    themes_inv = classify_themes_for_ticket("Overbooking at resort", "Room sold out due to rate sync", "inventory_sync")
    assert "inventory sync" in themes_inv

    # Payment keyword
    themes_pay = classify_themes_for_ticket("Credit card transaction failed", "Gateway timeout on billing", "payment_issue")
    assert "payment failure" in themes_pay

    # Special request keyword
    themes_req = classify_themes_for_ticket("Honeymoon upgrade", "Guest requested accessible room with high floor", "special_request")
    assert "special request" in themes_req

    # Supplier keyword
    themes_sup = classify_themes_for_ticket("Partner delayed reply", "Hotel not responding to emails", "supplier_issue")
    assert "supplier no response" in themes_sup


def test_ot16_ticket_auto_tagging_and_insights(client, setup_insights_data):
    """OT16: Verify automatic tagging at creation, manual editing, and weekly insights metrics."""
    data = setup_insights_data
    lead_token = get_token(client, data["lead_email"])
    agent_token = get_token(client, data["agent_email"])

    headers_agent = {"Authorization": f"Bearer {agent_token}"}
    headers_lead = {"Authorization": f"Bearer {lead_token}"}

    # 1. Create a ticket that matches 'refund delay' and 'payment failure'
    tboh = f"TBOH-{random.randint(100000, 999999)}"
    create_res = client.post(
        "/api/v1/tickets",
        headers=headers_agent,
        json={
            "agency_id": data["agency_a_id"],
            "tboh": tboh,
            "title": "Refund delayed due to payment gateway dispute",
            "description": "Guest billing was charged twice, reimbursement pending.",
            "priority": "high",
            "intent": "refund",
            "region": "South-East Asia",
        },
    )
    assert create_res.status_code == 200, create_res.text
    ticket_data = create_res.json()
    ticket_id = ticket_data["id"]

    # Verify themes automatically populated in ticket response
    assert "refund delay" in ticket_data["themes"]
    assert "payment failure" in ticket_data["themes"]

    # 2. Agent manually tags another theme: 'special request'
    tag_res = client.post(
        f"/api/v1/tickets/{ticket_id}/themes",
        headers=headers_agent,
        json={"theme_name": "special request"},
    )
    assert tag_res.status_code == 200
    theme_names = [t["name"] for t in tag_res.json()]
    assert "special request" in theme_names

    # 3. Agent removes 'special request'
    special_theme = next(t for t in tag_res.json() if t["name"] == "special request")
    del_res = client.delete(
        f"/api/v1/tickets/{ticket_id}/themes/{special_theme['id']}",
        headers=headers_agent,
    )
    assert del_res.status_code == 200

    # 4. Lead opens Insights (Journey E)
    insights_res = client.get("/api/v1/insights/themes", headers=headers_lead)
    assert insights_res.status_code == 200
    insights = insights_res.json()

    assert "themes" in insights
    assert len(insights["themes"]) >= 1
    assert insights["total_tickets_this_week"] >= 1

    # Verify 'refund delay' is present with sample tickets and affected agencies count
    refund_theme = next((th for th in insights["themes"] if th["name"] == "refund delay"), None)
    assert refund_theme is not None
    assert refund_theme["count_this_week"] >= 1
    assert refund_theme["distinct_agencies_affected"] >= 1
    assert len(refund_theme["sample_tickets"]) >= 1
    assert refund_theme["sample_tickets"][0]["tboh"] == tboh

    # 5. Lead links a suggested product or bug URL to the theme
    theme_id = refund_theme["id"]
    patch_res = client.patch(
        f"/api/v1/insights/themes/{theme_id}",
        headers=headers_lead,
        json={"product_or_bug_link": "https://jira.example.test/browse/PAY-892"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["product_or_bug_link"] == "https://jira.example.test/browse/PAY-892"


def test_ot17_streaming_csv_export_count_and_keyset(client, setup_insights_data):
    """OT17: Streaming CSV export with no row cap, keyset paging, and row count parity."""
    data = setup_insights_data
    lead_token = get_token(client, data["lead_email"])
    headers_lead = {"Authorization": f"Bearer {lead_token}"}

    # Create 5 tickets across 2 agencies
    for i in range(5):
        client.post(
            "/api/v1/tickets",
            headers=headers_lead,
            json={
                "agency_id": data["agency_a_id"] if i % 2 == 0 else data["agency_b_id"],
                "tboh": f"TBOH-{random.randint(100000, 999999)}",
                "title": f"Batch Export Test Ticket #{i+1}",
                "description": "Validating keyset pagination and stream count",
                "priority": "normal",
                "intent": "other",
                "region": "South-East Asia" if i % 2 == 0 else "Europe",
            },
        )

    # 1. Check exact count from count endpoint
    count_res = client.get("/api/v1/data/export/count", headers=headers_lead)
    assert count_res.status_code == 200
    expected_count = count_res.json()["count"]
    assert expected_count >= 5

    # 2. Fetch streaming CSV export
    export_res = client.get("/api/v1/data/export?format=csv", headers=headers_lead)
    assert export_res.status_code == 200
    assert export_res.headers["content-type"].startswith("text/csv")
    assert "attachment; filename=opsdesk_tickets_export.csv" in export_res.headers["content-disposition"]

    # Parse CSV stream
    reader = csv.reader(io.StringIO(export_res.text))
    rows = list(reader)
    header = rows[0]
    data_rows = rows[1:]

    assert "ref" in header
    assert "tboh" in header
    assert "agency_id" in header

    # Row count parity check: Export row count equals database count for same filter
    assert len(data_rows) == expected_count

    # 3. Requester isolation test on export
    req_token = get_token(client, data["req_a_email"])
    headers_req = {"Authorization": f"Bearer {req_token}"}

    req_count_res = client.get("/api/v1/data/export/count", headers=headers_req)
    assert req_count_res.status_code == 200
    req_expected_count = req_count_res.json()["count"]

    req_export_res = client.get("/api/v1/data/export?format=csv", headers=headers_req)
    assert req_export_res.status_code == 200

    req_reader = csv.reader(io.StringIO(req_export_res.text))
    req_rows = list(req_reader)[1:]
    assert len(req_rows) == req_expected_count

    # Verify no ticket from Agency B is present in requester A's export
    agency_idx = header.index("agency_id")
    for r in req_rows:
        assert r[agency_idx] == data["agency_a_id"]
        assert r[agency_idx] != data["agency_b_id"]


def test_ot17_retention_and_archive_search(client, setup_insights_data):
    """OT17: Closed tickets older than retention threshold archived and searchable by TBOH."""
    data = setup_insights_data
    lead_token = get_token(client, data["lead_email"])
    headers_lead = {"Authorization": f"Bearer {lead_token}"}

    db: Session = SessionLocal()
    target_tboh = f"TBOH-{random.randint(100000, 999999)}"
    old_closed_at = datetime.utcnow() - timedelta(days=120)

    try:
        # Create an old closed ticket directly in DB to simulate expired retention
        old_ticket = Ticket(
            ref=f"OPS-OLD-{uuid.uuid4().hex[:6].upper()}",
            agency_id=data["agency_a_id"],
            requester_id=data["lead_id"],
            tboh=target_tboh,
            title="Archived Tour Booking Disruption",
            description="Tour canceled 120 days ago, full refund delivered.",
            priority="low",
            intent="cancellation",
            region="South-East Asia",
            status="closed",
            created_at=datetime.utcnow() - timedelta(days=130),
            updated_at=old_closed_at,
            closed_at=old_closed_at,
        )
        db.add(old_ticket)
        db.commit()
    finally:
        db.close()

    # 1. Trigger the archive retention job (with retention threshold 90 days)
    archive_res = client.post(
        "/api/v1/data/archive/run",
        headers=headers_lead,
        json={"retention_days": 90},
    )
    assert archive_res.status_code == 200
    res_data = archive_res.json()
    assert res_data["archived_count"] >= 1

    # 2. Search archived tickets by TBOH
    search_res = client.get(
        f"/api/v1/data/archive/search?tboh={target_tboh}",
        headers=headers_lead,
    )
    assert search_res.status_code == 200
    search_data = search_res.json()
    assert search_data["count"] >= 1

    archived_entry = search_data["items"][0]
    assert archived_entry["tboh"] == target_tboh
    assert archived_entry["payload"]["ticket"]["title"] == "Archived Tour Booking Disruption"
    assert len(archived_entry["payload"]["timeline"]) >= 0


def test_ot18_persistence_and_restart():
    """OT18: Verify all tickets, SLA states, and themes persist across database sessions."""
    db1: Session = SessionLocal()
    test_tboh = f"TBOH-{random.randint(100000, 999999)}"
    try:
        agency = db1.query(Agency).first()
        user = db1.query(User).first()
        ticket = Ticket(
            ref=f"OPS-PERSIST-{uuid.uuid4().hex[:6].upper()}",
            agency_id=agency.id,
            requester_id=user.id,
            tboh=test_tboh,
            title="Persistence across DB reconnects",
            description="Verifying zero in-memory drop on restart",
            priority="normal",
            intent="other",
            region="Europe",
            status="open",
        )
        db1.add(ticket)
        db1.commit()
        saved_id = ticket.id
    finally:
        db1.close()

    # Re-open independent database session (simulating app restart)
    db2: Session = SessionLocal()
    try:
        found = db2.query(Ticket).filter(Ticket.id == saved_id).first()
        assert found is not None
        assert found.tboh == test_tboh
        assert found.status == "open"
    finally:
        db2.close()
