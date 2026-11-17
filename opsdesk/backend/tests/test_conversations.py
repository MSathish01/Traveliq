import uuid
from datetime import datetime, timezone
from fastapi.testclient import TestClient

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.database import SessionLocal
from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    OutboxMessage,
    RoutingDecision,
    SideConversation,
    SideMessage,
    SideRecipient,
    Ticket,
    TicketLink,
    TimelineEvent,
    TransferReview,
    User,
    UserSession,
)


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
    db = SessionLocal()
    try:
        t_ids = ticket_ids or []
        u_ids = user_ids or []
        a_ids = agency_ids or []
        if t_ids:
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


def test_ot09_side_conversation_keeps_own_recipient_list(client: TestClient):
    """OT09: Side conversation keeps its own recipient list and validates emails."""
    db = SessionLocal()
    agency = Agency(name=f"Agency OT09 {uuid.uuid4().hex[:6]}", region="South-East Asia", country="Thailand")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    agent = create_test_user("agent")
    user_ids = [agent.id]
    ticket_ids = []

    try:
        # Agent logs in
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": agent.email, "password": "test-password-123"},
        )
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create ticket
        t_resp = client.post(
            "/api/v1/tickets",
            json={
                "title": "Hotel voucher issue at checkin",
                "description": "Hotel has not confirmed the reservation for guest arrival.",
                "agency_id": agency.id,
                "tboh": "TBOH-883311",
                "priority": "high",
                "intent": "check_in_issue",
                "region": "South-East Asia",
            },
            headers=headers,
        )
        assert t_resp.status_code == 200, t_resp.text
        ticket = t_resp.json()
        ticket_ids.append(ticket["id"])

        # Create side conversation with explicit recipient list
        conv_resp = client.post(
            f"/api/v1/conversations/tickets/{ticket['id']}",
            json={
                "kind": "supplier",
                "subject": "Supplier checkin verification: Marriott Bangkok",
                "recipients": [
                    {"kind": "external_email", "value": "reservations@marriott-bkk.example.com"},
                    {"kind": "role_ref", "value": "ticket_owner"},
                ],
            },
            headers=headers,
        )
        assert conv_resp.status_code == 201, conv_resp.text
        conv_data = conv_resp.json()
        assert conv_data["kind"] == "supplier"
        assert conv_data["subject"] == "Supplier checkin verification: Marriott Bangkok"
        assert len(conv_data["recipients"]) == 2

        conv_id = conv_data["id"]

        # Recipient kind validation: Invalid email must be rejected with 400
        bad_rec_resp = client.post(
            f"/api/v1/conversations/{conv_id}/recipients",
            json={"kind": "external_email", "value": "not-an-email"},
            headers=headers,
        )
        assert bad_rec_resp.status_code == 400
        assert "Invalid email address" in bad_rec_resp.text

        # Add valid external recipient
        good_rec_resp = client.post(
            f"/api/v1/conversations/{conv_id}/recipients",
            json={"kind": "external_email", "value": "duty.manager@marriott-bkk.example.com"},
            headers=headers,
        )
        assert good_rec_resp.status_code == 201
        new_rec = good_rec_resp.json()
        assert new_rec["value"] == "duty.manager@marriott-bkk.example.com"

        # Verify conversation's recipient list is maintained explicitly
        fetch_resp = client.get(f"/api/v1/conversations/{conv_id}", headers=headers)
        assert fetch_resp.status_code == 200
        fetched = fetch_resp.json()
        active_recipients = fetched["recipients"]
        assert len(active_recipients) == 3

        # Deactivate / remove recipient
        del_resp = client.delete(
            f"/api/v1/conversations/{conv_id}/recipients/{new_rec['id']}",
            headers=headers,
        )
        assert del_resp.status_code == 200

        # Verify only 2 active recipients remain
        fetch_resp2 = client.get(f"/api/v1/conversations/{conv_id}", headers=headers)
        assert len(fetch_resp2.json()["recipients"]) == 2

    finally:
        cleanup_records(ticket_ids=ticket_ids, user_ids=user_ids, agency_ids=[agency.id])


def test_ot10_transfer_rechecks_recipients_and_saves_review(client: TestClient):
    """OT10: Reassigning/transferring ticket updates role-bound recipients, leaves external unchanged, and saves transfer review."""
    db = SessionLocal()
    agency = Agency(name=f"Agency OT10 {uuid.uuid4().hex[:6]}", region="South-East Asia", country="Singapore")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    agent1 = create_test_user("agent")
    agent2 = create_test_user("agent")
    user_ids = [agent1.id, agent2.id]
    ticket_ids = []

    try:
        # Agent 1 logs in
        login1 = client.post(
            "/api/v1/auth/login",
            json={"email": agent1.email, "password": "test-password-123"},
        )
        headers1 = {"Authorization": f"Bearer {login1.json()['access_token']}"}

        # Create ticket and assign to Agent 1
        t_resp = client.post(
            "/api/v1/tickets",
            json={
                "title": "Flight schedule change flight void",
                "description": "Airline cancelled segment without alternative.",
                "agency_id": agency.id,
                "tboh": "TBOH-991204",
                "priority": "urgent",
                "intent": "cancellation",
                "region": "South-East Asia",
            },
            headers=headers1,
        )
        ticket = t_resp.json()
        ticket_ids.append(ticket["id"])

        # Explicitly assign to agent1
        assign_resp = client.post(
            f"/api/v1/tickets/{ticket['id']}/assign",
            json={"owner_id": agent1.id},
            headers=headers1,
        )
        assert assign_resp.status_code == 200

        # Create side conversation with:
        # 1. external_email ("partner@singaporeair.com")
        # 2. internal_user (agent1.id)
        # 3. role_ref ("ticket_owner")
        conv_resp = client.post(
            f"/api/v1/conversations/tickets/{ticket['id']}",
            json={
                "kind": "supplier",
                "subject": "Airline cancellation review SQ451",
                "recipients": [
                    {"kind": "external_email", "value": "partner@singaporeair.example.com"},
                    {"kind": "internal_user", "value": agent1.id},
                    {"kind": "role_ref", "value": "ticket_owner"},
                ],
            },
            headers=headers1,
        )
        assert conv_resp.status_code == 201
        conv_id = conv_resp.json()["id"]

        # Transfer ticket from agent1 to agent2 using POST /tickets/{id}/transfer
        transfer_resp = client.post(
            f"/api/v1/tickets/{ticket['id']}/transfer",
            json={
                "new_owner_id": agent2.id,
                "note": "Transferring SQ flight void to Gulf / SE Asia specialist desk.",
            },
            headers=headers1,
        )
        assert transfer_resp.status_code == 200, transfer_resp.text
        transfer_data = transfer_resp.json()

        assert transfer_data["ticket_id"] == ticket["id"]
        assert transfer_data["previous_owner_id"] == agent1.id
        assert transfer_data["new_owner_id"] == agent2.id
        assert len(transfer_data["reviews"]) == 1

        review = transfer_data["reviews"][0]
        assert review["conversation_id"] == conv_id

        # Verify before recipients state
        before_recipients = review["before_recipients"]
        before_owner_rec = next(r for r in before_recipients if r["kind"] == "role_ref")
        assert agent1.name in before_owner_rec["display_name"]

        # Verify after recipients state
        after_recipients = review["after_recipients"]
        
        # 1. External email must be UNCHANGED
        ext_rec = next(r for r in after_recipients if r["kind"] == "external_email")
        assert ext_rec["value"] == "partner@singaporeair.example.com"
        assert "remains unchanged" in ext_rec["note"]

        # 2. Internal user (agent1) remains unchanged, flagged as previous owner
        int_rec = next(r for r in after_recipients if r["kind"] == "internal_user")
        assert int_rec["value"] == agent1.id
        assert "previous owner" in int_rec["note"].lower()

        # 3. Role-bound recipient ('ticket_owner') must re-resolve to agent2!
        role_rec = next(r for r in after_recipients if r["kind"] == "role_ref")
        assert agent2.name in role_rec["display_name"]
        assert agent2.name in role_rec["note"]

        # Verify transfer review is stored in database
        db_review = client.get(
            f"/api/v1/conversations/tickets/{ticket['id']}/transfer-reviews",
            headers=headers1,
        )
        assert db_review.status_code == 200
        reviews_stored = db_review.json()
        assert len(reviews_stored) >= 1
        assert reviews_stored[0]["ticket_id"] == ticket["id"]

        # Verify timeline event recorded
        tl_resp = client.get(f"/api/v1/tickets/{ticket['id']}/timeline", headers=headers1)
        events = tl_resp.json()
        assert any(e["type"] == "ticket.transferred" for e in events)

    finally:
        cleanup_records(ticket_ids=ticket_ids, user_ids=user_ids, agency_ids=[agency.id])


def test_ot11_internal_notes_never_reach_outbox(client: TestClient):
    """OT11: Internal notes distinct from external replies; internal notes never reach outbox or requesters."""
    db = SessionLocal()
    agency = Agency(name=f"Agency OT11 {uuid.uuid4().hex[:6]}", region="Europe", country="France")
    db.add(agency)
    db.commit()
    db.refresh(agency)
    db.close()

    agent = create_test_user("agent")
    requester = create_test_user("requester", agency_id=agency.id)
    user_ids = [agent.id, requester.id]
    ticket_ids = []

    try:
        # Agent logs in
        agent_login = client.post(
            "/api/v1/auth/login",
            json={"email": agent.email, "password": "test-password-123"},
        )
        agent_headers = {"Authorization": f"Bearer {agent_login.json()['access_token']}"}

        # Requester logs in
        req_login = client.post(
            "/api/v1/auth/login",
            json={"email": requester.email, "password": "test-password-123"},
        )
        req_headers = {"Authorization": f"Bearer {req_login.json()['access_token']}"}

        # Create ticket
        t_resp = client.post(
            "/api/v1/tickets",
            json={
                "title": "Refund discrepancy for French rail booking",
                "description": "Customer was charged twice during checkout.",
                "agency_id": agency.id,
                "tboh": "TBOH-442299",
                "priority": "normal",
                "intent": "payment_issue",
                "region": "Europe",
            },
            headers=agent_headers,
        )
        ticket = t_resp.json()
        ticket_ids.append(ticket["id"])

        # Create side conversation with external recipient
        conv_resp = client.post(
            f"/api/v1/conversations/tickets/{ticket['id']}",
            json={
                "kind": "supplier",
                "subject": "Dispute gateway double-charge SNCF",
                "recipients": [
                    {"kind": "external_email", "value": "support@sncf-connect.example.com"},
                ],
            },
            headers=agent_headers,
        )
        conv = conv_resp.json()
        conv_id = conv["id"]

        # 1. Post Internal Note (visibility="internal")
        note_resp = client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            json={
                "visibility": "internal",
                "body": "INTERNAL NOTE: Checking gateway log #994. Please do not share card details externally.",
            },
            headers=agent_headers,
        )
        assert note_resp.status_code == 201
        note_data = note_resp.json()
        assert note_data["visibility"] == "internal"

        # Check outbox: MUST BE EMPTY for internal notes (OT11)
        outbox_resp = client.get(f"/api/v1/conversations/{conv_id}/outbox", headers=agent_headers)
        assert outbox_resp.status_code == 200
        assert len(outbox_resp.json()) == 0

        # Requester inspects conversations: Must NOT see internal notes!
        req_convs = client.get(f"/api/v1/conversations/tickets/{ticket['id']}", headers=req_headers)
        assert req_convs.status_code == 200
        req_msgs = req_convs.json()[0]["messages"]
        assert len(req_msgs) == 0  # Internal note is hidden from requester

        # 2. Post External Reply (visibility="external")
        reply_resp = client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            json={
                "visibility": "external",
                "body": "Dear SNCF Partner, please confirm void of transaction TX-9921.",
            },
            headers=agent_headers,
        )
        assert reply_resp.status_code == 201

        # Check outbox: Outbox message created for active recipient!
        outbox_resp2 = client.get(f"/api/v1/conversations/{conv_id}/outbox", headers=agent_headers)
        assert outbox_resp2.status_code == 200
        outbox_items = outbox_resp2.json()
        assert len(outbox_items) == 1
        assert outbox_items[0]["recipient"] == "support@sncf-connect.example.com"
        assert outbox_items[0]["status"] in {"delivered", "queued", "sent"}

        # Requester can now see external message
        req_convs2 = client.get(f"/api/v1/conversations/tickets/{ticket['id']}", headers=req_headers)
        assert len(req_convs2.json()[0]["messages"]) == 1
        assert req_convs2.json()[0]["messages"][0]["visibility"] == "external"

    finally:
        cleanup_records(ticket_ids=ticket_ids, user_ids=user_ids, agency_ids=[agency.id])


def test_outbox_simulated_delivery_and_retry(client: TestClient):
    """Tests outbox delivery failure simulation and retry action with attempt limit."""
    db = SessionLocal()
    agency = Agency(name=f"Agency Outbox {uuid.uuid4().hex[:6]}", region="Americas", country="USA")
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

        t_resp = client.post(
            "/api/v1/tickets",
            json={
                "title": "Hotel supplier fail simulation",
                "description": "Simulate outbox failure and retry mechanism.",
                "agency_id": agency.id,
                "tboh": "TBOH-661122",
                "priority": "normal",
                "intent": "supplier_issue",
                "region": "Americas",
            },
            headers=headers,
        )
        ticket = t_resp.json()
        ticket_ids.append(ticket["id"])

        # Side conversation with email that triggers failure simulation
        conv_resp = client.post(
            f"/api/v1/conversations/tickets/{ticket['id']}",
            json={
                "kind": "supplier",
                "subject": "Failing supplier thread",
                "recipients": [
                    {"kind": "external_email", "value": "dispatch@fail-simulation.example.com"},
                ],
            },
            headers=headers,
        )
        conv_id = conv_resp.json()["id"]

        # Send external message to failing recipient
        client.post(
            f"/api/v1/conversations/{conv_id}/messages",
            json={
                "visibility": "external",
                "body": "Simulated message to trigger MTA rejection.",
            },
            headers=headers,
        )

        outbox_items = client.get(f"/api/v1/conversations/{conv_id}/outbox", headers=headers).json()
        assert len(outbox_items) == 1
        failed_item = outbox_items[0]
        assert failed_item["status"] == "failed"
        assert failed_item["attempts"] == 1
        assert failed_item["error"] is not None

        # Retry the failed outbox item
        retry_resp = client.post(
            f"/api/v1/conversations/outbox/{failed_item['id']}/retry",
            headers=headers,
        )
        assert retry_resp.status_code == 200
        retried = retry_resp.json()
        assert retried["attempts"] == 2
        # Unless marked permanent_fail, standard retry recovers to delivered
        assert retried["status"] == "delivered"
        assert retried["error"] is None

    finally:
        cleanup_records(ticket_ids=ticket_ids, user_ids=user_ids, agency_ids=[agency.id])
