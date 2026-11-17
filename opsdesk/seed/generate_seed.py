import os
import sys
from pathlib import Path

from sqlalchemy.orm import Session

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.database import Base, SessionLocal, engine
from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    ConfigVersion,
    OutboxMessage,
    SideConversation,
    SideMessage,
    SideRecipient,
    Ticket,
    TimelineEvent,
    TransferReview,
    User,
)

AGENCIES = [
    ("Northstar Travel", "North America", "United States", "gold"),
    ("Saffron Routes", "Middle East", "United Arab Emirates", "silver"),
    ("Lotus Horizon", "South-East Asia", "Thailand", "gold"),
    ("Atlantic Getaways", "Europe", "Portugal", "standard"),
]


def user_rows(agency_by_name: dict[str, Agency]) -> list[dict]:
    rows = []
    for agency_name, email_prefix, name in [
        ("Northstar Travel", "northstar", "Northstar Requester"),
        ("Saffron Routes", "saffron", "Saffron Requester"),
        ("Lotus Horizon", "lotus", "Lotus Requester"),
        ("Atlantic Getaways", "atlantic", "Atlantic Requester"),
    ]:
        rows.append(
            {
                "name": name,
                "email": f"requester@{email_prefix}.example.test",
                "role": "requester",
                "agency_id": agency_by_name[agency_name].id,
                "regions": [agency_by_name[agency_name].region],
            }
        )

    for index, (name, region) in enumerate(
        [
            ("Asha Patel", "South-East Asia"),
            ("Omar Hassan", "Middle East"),
            ("Mia Chen", "South-East Asia"),
            ("Noah Silva", "Europe"),
            ("Ava Brooks", "North America"),
            ("Leo Martin", "Europe"),
        ],
        start=1,
    ):
        rows.append(
            {
                "name": name,
                "email": f"agent{index}@opsdesk.example.test",
                "role": "agent",
                "agency_id": None,
                "regions": [region],
            }
        )

    for name, email, role, regions in [
        ("Sara Khan", "em1@opsdesk.example.test", "escalation_manager", ["Middle East", "South-East Asia"]),
        ("Daniel Costa", "em2@opsdesk.example.test", "escalation_manager", ["Europe", "North America"]),
        ("Priya Shah", "lead@opsdesk.example.test", "lead", ["All"]),
        ("Morgan Lee", "admin@opsdesk.example.test", "admin", ["All"]),
    ]:
        rows.append(
            {"name": name, "email": email, "role": role, "agency_id": None, "regions": regions}
        )
    return rows


def seed(db: Session, password: str) -> None:
    agency_by_name = {}
    for name, region, country, tier in AGENCIES:
        agency = db.query(Agency).filter(Agency.name == name).one_or_none()
        if agency is None:
            agency = Agency(name=name, region=region, country=country, tier=tier)
            db.add(agency)
            db.flush()
        agency_by_name[name] = agency

    password_hash = hash_password(password)
    users_by_email = {}
    for row in user_rows(agency_by_name):
        user = db.query(User).filter(User.email == row["email"]).one_or_none()
        if user is None:
            user = User(password_hash=password_hash, **row)
            db.add(user)
            db.flush()
        users_by_email[user.email] = user

    sample_tickets = [
        (
            "OPS-100001",
            "Northstar Travel",
            "requester@northstar.example.test",
            "TBOH-100245",
            "Refund not received",
            "Refund for a completed booking has not reached the agency.",
            "high",
            "refund",
        ),
        (
            "OPS-100002",
            "Saffron Routes",
            "requester@saffron.example.test",
            "TBOH-200318",
            "Guest cannot check in",
            "The guest is at the hotel and the voucher is not accepted.",
            "urgent",
            "check_in_issue",
        ),
    ]
    for ref, agency_name, requester_email, tboh, title, description, priority, intent in sample_tickets:
        ticket = db.query(Ticket).filter(Ticket.ref == ref).one_or_none()
        if ticket is None:
            ticket = Ticket(
                ref=ref,
                agency_id=agency_by_name[agency_name].id,
                requester_id=users_by_email[requester_email].id,
                tboh=tboh,
                title=title,
                description=description,
                priority=priority,
                intent=intent,
                status="new",
                queue="triage",
            )
            db.add(ticket)
            db.flush()
            db.add(
                TimelineEvent(
                    ticket_id=ticket.id,
                    actor_id=ticket.requester_id,
                    type="ticket.created",
                    summary="Ticket created from synthetic demo data",
                    metadata_json={"seeded": True},
                )
            )

    # Journey C Seed: Transferred ticket with active supplier side conversation & role-bound recipient
    c_ticket = db.query(Ticket).filter(Ticket.ref == "OPS-100003").one_or_none()
    if c_ticket is None:
        agent1 = users_by_email.get("agent1@opsdesk.example.test")
        agent2 = users_by_email.get("agent2@opsdesk.example.test")
        lotus_req = users_by_email.get("requester@lotus.example.test")
        lotus_agency = agency_by_name.get("Lotus Horizon")

        if agent1 and agent2 and lotus_req and lotus_agency:
            c_ticket = Ticket(
                ref="OPS-100003",
                agency_id=lotus_agency.id,
                requester_id=lotus_req.id,
                tboh="TBOH-300412",
                title="Rate discrepancy check: Marriott Resort Phuket",
                description="Voucher indicates $180/night inclusive of tax, hotel charging guest $220 upon check-in.",
                priority="high",
                intent="inventory_sync",
                status="open",
                owner_id=agent2.id,
                queue="assigned",
                region="South-East Asia",
            )
            db.add(c_ticket)
            db.flush()

            # Side conversation with supplier
            conv = SideConversation(
                ticket_id=c_ticket.id,
                kind="supplier",
                subject="Phuket Marriott Reservation Rate Adjustment",
                created_by=agent1.id,
                status="active",
            )
            db.add(conv)
            db.flush()

            # Explicit recipients: external, internal (prev owner), role_ref
            rec_ext = SideRecipient(
                conversation_id=conv.id,
                kind="external_email",
                value="reservations@marriott-phuket.example.test",
                active=True,
            )
            rec_prev = SideRecipient(
                conversation_id=conv.id,
                kind="internal_user",
                value=agent1.id,
                active=True,
            )
            rec_role = SideRecipient(
                conversation_id=conv.id,
                kind="role_ref",
                value="ticket_owner",
                active=True,
            )
            db.add_all([rec_ext, rec_prev, rec_role])
            db.flush()

            # Internal note (never in outbox)
            msg_int = SideMessage(
                conversation_id=conv.id,
                visibility="internal",
                body="Audited contract rate: contracted rate is $180. Awaiting GM approval on supplier end.",
                author_id=agent1.id,
            )
            # External reply (in outbox)
            msg_ext = SideMessage(
                conversation_id=conv.id,
                visibility="external",
                body="Dear Reservations, please apply voucher rate of $180 net for booking TBOH-300412.",
                author_id=agent1.id,
            )
            db.add_all([msg_int, msg_ext])
            db.flush()

            # Outbox message delivered
            outbox_msg = OutboxMessage(
                conversation_id=conv.id,
                message_id=msg_ext.id,
                recipient="reservations@marriott-phuket.example.test",
                status="delivered",
                payload={"subject": conv.subject, "body": msg_ext.body},
                attempts=1,
            )
            db.add(outbox_msg)

            # Transfer review saved
            tr = TransferReview(
                ticket_id=c_ticket.id,
                conversation_id=conv.id,
                before={
                    "recipients": [
                        {"id": rec_ext.id, "kind": "external_email", "value": rec_ext.value},
                        {"id": rec_prev.id, "kind": "internal_user", "value": agent1.id, "display_name": f"{agent1.name} (agent)"},
                        {"id": rec_role.id, "kind": "role_ref", "value": "ticket_owner", "display_name": f"{agent1.name} [Ticket Owner]"},
                    ]
                },
                after={
                    "recipients": [
                        {"id": rec_ext.id, "kind": "external_email", "value": rec_ext.value, "note": "External recipient remains unchanged."},
                        {"id": rec_prev.id, "kind": "internal_user", "value": agent1.id, "note": "Internal user remains unchanged (flagged as previous owner)."},
                        {"id": rec_role.id, "kind": "role_ref", "value": "ticket_owner", "note": f"Role-bound recipient 'ticket_owner' re-resolved from {agent1.name} to {agent2.name}."},
                    ]
                },
            )
            db.add(tr)

            # Timeline events
            db.add(
                TimelineEvent(
                    ticket_id=c_ticket.id,
                    actor_id=agent1.id,
                    type="ticket.transferred",
                    summary=f"Ticket transferred from {agent1.name} to {agent2.name}. Recipient review performed.",
                    metadata_json={"previous_owner_id": agent1.id, "new_owner_id": agent2.id},
                )
            )

    if db.query(ConfigVersion).count() == 0:
        db.add(
            ConfigVersion(
                version=1,
                active=True,
                config={
                    "routing_weights": {
                        "region": 40,
                        "availability": 25,
                        "capacity": 20,
                        "intent_skill": 15,
                    },
                    "sla_hours": {
                        "urgent": 4,
                        "high": 8,
                        "normal": 24,
                        "low": 48,
                    },
                },
            )
        )

    db.add(
        AuditEvent(
            action="seed.foundation",
            object_type="demo_data",
            metadata_json={"synthetic": True},
        )
    )
    db.commit()


def main() -> None:
    password = os.environ.get("OPSDESK_DEMO_PASSWORD", "")
    if len(password.encode("utf-8")) < 12 or len(password.encode("utf-8")) > 72:
        raise SystemExit(
            "Set OPSDESK_DEMO_PASSWORD to a password between 12 and 72 UTF-8 bytes before seeding."
        )
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed(db, password)
    print("Synthetic Phase 1 seed data is ready.")
    print("Demo user passwords are supplied only through OPSDESK_DEMO_PASSWORD.")


if __name__ == "__main__":
    main()
