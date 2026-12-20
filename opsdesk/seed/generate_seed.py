import os
import sys
from datetime import datetime, timedelta, timezone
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
    Escalation,
    OutboxMessage,
    SideConversation,
    SideMessage,
    SideRecipient,
    SlaState,
    Theme,
    Ticket,
    TicketLink,
    TicketTheme,
    TimelineEvent,
    TransferReview,
    User,
)
from opsdesk.backend.app.insights.service import auto_tag_ticket_themes, ensure_default_themes
from opsdesk.backend.app.sla.service import update_ticket_sla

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

    # Ensure default themes (MVP-5)
    ensure_default_themes(db)

    # Journey D & E seeds: Travel-Aware SLA and Weekly Insights
    now = datetime.now(timezone.utc)

    # Journey D: At-risk near check-in ticket
    if db.query(Ticket).filter(Ticket.ref == "OPS-100004").one_or_none() is None:
        northstar_req = users_by_email.get("requester@northstar.example.test")
        agent_ava = users_by_email.get("agent5@opsdesk.example.test")
        agency_ns = agency_by_name.get("Northstar Travel")
        if northstar_req and agency_ns:
            d_at_risk = Ticket(
                ref="OPS-100004",
                agency_id=agency_ns.id,
                requester_id=northstar_req.id,
                tboh="TBOH-400192",
                title="Guest arrival today: Voucher voucher not found in property PMS",
                description="Guest is checking in today in 3 hours. Front desk says reservation cannot be located under TBOH-400192.",
                priority="urgent",
                intent="check_in_issue",
                status="assigned",
                owner_id=agent_ava.id if agent_ava else None,
                queue="assigned",
                region="North America",
                check_in_at=now + timedelta(hours=3),
                created_at=now - timedelta(hours=2),
                due_at=now + timedelta(hours=1),
            )
            db.add(d_at_risk)
            db.flush()

    # Journey D: Escalated ticket in escalation queue
    if db.query(Ticket).filter(Ticket.ref == "OPS-100005").one_or_none() is None:
        saffron_req = users_by_email.get("requester@saffron.example.test")
        em1 = users_by_email.get("em1@opsdesk.example.test")
        agency_sf = agency_by_name.get("Saffron Routes")
        if saffron_req and em1 and agency_sf:
            d_escalated = Ticket(
                ref="OPS-100005",
                agency_id=agency_sf.id,
                requester_id=saffron_req.id,
                tboh="TBOH-500733",
                title="VIP Booking escalation: Burj Al Arab suite unavailable",
                description="Agency CEO called regarding VIP family arrival. Supplier unresponsive to standard ops inquiries.",
                priority="urgent",
                intent="check_in_issue",
                status="escalated",
                owner_id=em1.id,
                queue="escalation",
                region="Middle East",
                check_in_at=now + timedelta(hours=4),
                created_at=now - timedelta(hours=5),
                due_at=now - timedelta(hours=1),
            )
            db.add(d_escalated)
            db.flush()
            db.add(
                Escalation(
                    ticket_id=d_escalated.id,
                    manager_id=em1.id,
                    reason_code="CHECKIN_IMMINENT",
                    note="High-value agency escalation. Guest at airport, immediate hotel general manager contact required.",
                )
            )

    # Journey E: Multi-agency, multi-week insights themes
    journey_e_specs = [
        ("OPS-100006", "Northstar Travel", "requester@northstar.example.test", "TBOH-600122",
         "Delayed refund for cancelled flight booking", "Passenger cancelled within 24h, refund pending for 14 days.",
         "high", "refund", now - timedelta(days=2)),
        ("OPS-100007", "Saffron Routes", "requester@saffron.example.test", "TBOH-700145",
         "Refund delayed after supplier bankruptcy", "Airline insolvency refund claim delayed past contractual SLA window.",
         "normal", "refund", now - timedelta(days=9)),
        ("OPS-100008", "Lotus Horizon", "requester@lotus.example.test", "TBOH-800293",
         "Payment gateway failure on credit card capture", "Payment processor rejected 3DS verification, booking stuck in unpaid state.",
         "urgent", "payment_failure", now - timedelta(days=1)),
        ("OPS-100009", "Atlantic Getaways", "requester@atlantic.example.test", "TBOH-900331",
         "Room inventory sync delay on wholesale feed", "Inventory availability sync lag causing double bookings at Lisbon Grand Hotel.",
         "high", "inventory_sync", now - timedelta(days=10)),
    ]

    for ref, ag_name, req_email, tboh, title, desc, prio, intent, created_time in journey_e_specs:
        if db.query(Ticket).filter(Ticket.ref == ref).one_or_none() is None:
            agency_obj = agency_by_name.get(ag_name)
            req_user = users_by_email.get(req_email)
            if agency_obj and req_user:
                t = Ticket(
                    ref=ref,
                    agency_id=agency_obj.id,
                    requester_id=req_user.id,
                    tboh=tboh,
                    title=title,
                    description=desc,
                    priority=prio,
                    intent=intent,
                    status="open",
                    queue="triage",
                    region=agency_obj.region,
                    created_at=created_time,
                )
                db.add(t)
                db.flush()

    # Set suggested bug links on themes
    theme_refund = db.query(Theme).filter(Theme.name == "refund delay").one_or_none()
    if theme_refund and not theme_refund.product_or_bug_link:
        theme_refund.product_or_bug_link = "https://jira.example.test/browse/PAY-402"
    theme_sync = db.query(Theme).filter(Theme.name == "inventory sync").one_or_none()
    if theme_sync and not theme_sync.product_or_bug_link:
        theme_sync.product_or_bug_link = "https://jira.example.test/browse/SYNC-881"

    # Auto-tag all tickets in database with rule-based themes
    for ticket in db.query(Ticket).all():
        auto_tag_ticket_themes(db, ticket)

    # -------------------------------------------------------------
    # Journey A Seed: "Same refund, three contacts" (Section 6 & 11.3)
    # One agency (Northstar), one TBOH (TBOH-777001), refund intent, 3 contacts
    # -------------------------------------------------------------
    ns_agency = agency_by_name.get("Northstar Travel")
    ns_req = users_by_email.get("requester@northstar.example.test")
    if ns_agency and ns_req:
        t_a1 = db.query(Ticket).filter(Ticket.ref == "OPS-100010").one_or_none()
        if not t_a1:
            t_a1 = Ticket(
                ref="OPS-100010",
                agency_id=ns_agency.id,
                requester_id=ns_req.id,
                tboh="TBOH-777001",
                title="Lufthansa flight cancellation LH450: Initial refund claim",
                description="Passenger flight was cancelled due to carrier strike. Agency submitted full refund request per EU261.",
                priority="normal",
                intent="refund",
                intent_source="manual",
                status="resolved",
                queue="triage",
                region="North America",
                created_at=now - timedelta(days=5),
            )
            db.add(t_a1)
            db.flush()

        t_a2 = db.query(Ticket).filter(Ticket.ref == "OPS-100011").one_or_none()
        if not t_a2:
            t_a2 = Ticket(
                ref="OPS-100011",
                agency_id=ns_agency.id,
                requester_id=ns_req.id,
                tboh="TBOH-777001",
                title="Status check: Missing refund for cancelled flight LH450",
                description="Passenger contacting agency asking for refund update. Bank statement shows no credit after 3 business days.",
                priority="high",
                intent="refund",
                intent_source="suggested",
                status="open",
                queue="triage",
                region="North America",
                created_at=now - timedelta(days=2),
            )
            db.add(t_a2)
            db.flush()

            # Link t_a2 to t_a1 via Rule L1
            if not db.query(TicketLink).filter(TicketLink.ticket_id == t_a2.id, TicketLink.linked_ticket_id == t_a1.id).first():
                db.add(TicketLink(ticket_id=t_a2.id, linked_ticket_id=t_a1.id, rule="L1", strength="strong"))

        t_a3 = db.query(Ticket).filter(Ticket.ref == "OPS-100012").one_or_none()
        if not t_a3:
            t_a3 = Ticket(
                ref="OPS-100012",
                agency_id=ns_agency.id,
                requester_id=ns_req.id,
                tboh="TBOH-777001",
                title="URGENT: Escalated passenger refund request for TBOH-777001",
                description="Passenger threatening chargeback if refund is not credited within 24 hours. Requires ops intervention.",
                priority="urgent",
                intent="refund",
                intent_source="suggested",
                status="new",
                queue="triage",
                region="North America",
                created_at=now - timedelta(hours=1),
            )
            db.add(t_a3)
            db.flush()

            # Link t_a3 to t_a1 and t_a2 via Rule L1
            db.add(TicketLink(ticket_id=t_a3.id, linked_ticket_id=t_a1.id, rule="L1", strength="strong"))
            db.add(TicketLink(ticket_id=t_a3.id, linked_ticket_id=t_a2.id, rule="L1", strength="strong"))

    # -------------------------------------------------------------
    # Smart Intake & Innovation Seed Items (Phase 8 / Section 6)
    # -------------------------------------------------------------
    if db.query(Ticket).filter(Ticket.ref == "OPS-HELD-001").one_or_none() is None and ns_agency and ns_req:
        t_held = Ticket(
            ref="OPS-HELD-001",
            agency_id=ns_agency.id,
            requester_id=ns_req.id,
            tboh="TBOH-999001",
            title="Burst submission flood copy #5",
            description="Automated booking scraper burst submission payload copy.",
            priority="normal",
            intent="other",
            status="new",
            queue="intake_held",
            region="North America",
            intake_status="held",
            intake_score=85,
            intake_color="red",
            intake_reasons=["FLOOD_SURPLUS: Burst of 5+ identical tickets in 5m", "HIGH_FREQUENCY (+20)"],
            created_at=now - timedelta(minutes=15),
        )
        db.add(t_held)

    if db.query(Ticket).filter(Ticket.ref == "OPS-FLAG-002").one_or_none() is None and ns_agency and ns_req:
        t_flag = Ticket(
            ref="OPS-FLAG-002",
            agency_id=ns_agency.id,
            requester_id=ns_req.id,
            tboh="TBOH-999002",
            title="Repeated supplier rate verification inquiry",
            description="Agency inquiry with 2 prior submissions on same TBOH in past hour.",
            priority="normal",
            intent="inventory_sync",
            status="open",
            queue="triage",
            region="North America",
            intake_status="flagged",
            intake_score=40,
            intake_color="yellow",
            intake_reasons=["HIGH_FREQUENCY (+20)", "DUPLICATE_REPEAT (+20)"],
            created_at=now - timedelta(minutes=45),
        )
        db.add(t_flag)

    if db.query(Ticket).filter(Ticket.ref == "OPS-SAVE-003").one_or_none() is None and ns_agency and ns_req:
        agent_ava = users_by_email.get("agent5@opsdesk.example.test")
        t_save = Ticket(
            ref="OPS-SAVE-003",
            agency_id=ns_agency.id,
            requester_id=ns_req.id,
            tboh="TBOH-999003",
            title="Save Window Alert: Hotel voucher check-in today",
            description="Queue backlog handling delay exceeds remaining SLA window before passenger arrival.",
            priority="urgent",
            intent="check_in_issue",
            status="open",
            owner_id=agent_ava.id if agent_ava else None,
            queue="assigned",
            region="North America",
            check_in_at=now + timedelta(hours=6),
            due_at=now + timedelta(hours=1),
            urgency_score=88,
            urgency_breakdown={"priority_pts": 35, "trip_clock_pts": 30, "sla_share_pts": 15, "agency_tier_pts": 8},
            save_window_active=True,
            save_window_breach_minutes=35,
            created_at=now - timedelta(hours=3),
        )
        db.add(t_save)

    # Seed tickets covering all check-in / LCD distance buckets (24h-72h, 72h-7d, >7d)
    bucket_rows = [
        (
            "OPS-DIST-48H",
            "TBOH-710048",
            "Pre-arrival room configuration request (48h)",
            "Guest requests twin beds and airport transfer confirmation 48h prior to arrival.",
            "high",
            "amendment",
            now + timedelta(hours=48),
            now + timedelta(hours=36),
        ),
        (
            "OPS-DIST-5D",
            "TBOH-710120",
            "Free-cancellation deadline verification (5 days)",
            "Agency requesting written LCD confirmation before supplier penalty window begins.",
            "normal",
            "cancellation",
            now + timedelta(days=7),
            now + timedelta(days=5),
        ),
        (
            "OPS-DIST-14D",
            "TBOH-710336",
            "Long-range group booking invoice query (14 days)",
            "Agency accounting checking payment schedule two weeks ahead of check-in.",
            "low",
            "payment_issue",
            now + timedelta(days=14),
            now + timedelta(days=10),
        ),
    ]
    if ns_agency and ns_req:
        for ref, tboh, title, desc, prio, intent_val, ci_dt, lcd_dt in bucket_rows:
            if db.query(Ticket).filter(Ticket.ref == ref).one_or_none() is None:
                t_bucket = Ticket(
                    ref=ref,
                    agency_id=ns_agency.id,
                    requester_id=ns_req.id,
                    tboh=tboh,
                    title=title,
                    description=desc,
                    priority=prio,
                    intent=intent_val,
                    status="open",
                    queue="triage",
                    region="North America",
                    check_in_at=ci_dt,
                    lcd_at=lcd_dt,
                )
                db.add(t_bucket)
                db.flush()
                auto_tag_ticket_themes(db, t_bucket)

    # Initialize SLA for all tickets
    for ticket in db.query(Ticket).all():
        try:
            update_ticket_sla(db, ticket)
        except Exception:
            pass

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

    # T9: Seed old closed tickets eligible for archival (> 90 days old)
    _seed_old_closed_tickets(db)

    db.commit()


def _seed_old_closed_tickets(db: Session) -> None:
    """
    T9: Seed old closed tickets to demonstrate archival.

    Creates synthetic tickets closed > 90 days ago so the admin can run
    "Run Archive Now" and immediately see results in the demo.
    """
    agency = db.query(Agency).filter(Agency.name == "Northstar Travel").first()
    requester = db.query(User).filter(User.role == "requester").first()
    if not agency or not requester:
        return

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    old_tickets_data = [
        ("OPS-OLD-001", "TBOH-800001", "Refund processed: booking Oct 2026", "refund",    "low",    100),
        ("OPS-OLD-002", "TBOH-800002", "Hotel voucher confirmed Oct 2026",   "voucher_confirmation", "normal", 95),
        ("OPS-OLD-003", "TBOH-800003", "Cancellation completed Sep 2026",    "cancellation", "normal", 110),
        ("OPS-OLD-004", "TBOH-800004", "Amendment done Sep 2026",            "amendment",  "low",    120),
        ("OPS-OLD-005", "TBOH-800005", "Payment reconciled Aug 2026",        "payment_issue", "low",  150),
    ]

    for ref, tboh, title, intent, priority, days_ago in old_tickets_data:
        if db.query(Ticket).filter(Ticket.ref == ref).one_or_none() is not None:
            continue

        closed_dt = now - timedelta(days=days_ago)
        created_dt = closed_dt - timedelta(days=3)

        ticket = Ticket(
            ref=ref,
            agency_id=agency.id,
            requester_id=requester.id,
            tboh=tboh,
            title=title,
            description=f"Synthetic old closed ticket for archival demo. Created {days_ago} days ago.",
            priority=priority,
            intent=intent,
            status="closed",
            queue="closed",
            region="North America",
            source="web_form",
            intake_status="cleared",
            intake_color="green",
            intake_reasons=[],
            urgency_score=0,
            urgency_breakdown={},
            save_window_active=False,
            ack_sent=True,
            created_at=created_dt,
            updated_at=closed_dt,
            closed_at=closed_dt,
            archived=False,   # eligible but not yet archived
            archived_at=None,
        )
        db.add(ticket)
        db.flush()

        db.add(TimelineEvent(
            ticket_id=ticket.id,
            actor_id=requester.id,
            type="ticket.created",
            summary="Ticket created (old — seeded for archival demo)",
            metadata_json={"seeded": True, "days_ago": days_ago},
        ))


def seed_bulk_tickets(db: Session, count: int = 3500) -> None:
    """Generates N synthetic tickets in bulk for Journey E / OT17 load testing."""
    agency = db.query(Agency).first()
    requester = db.query(User).filter(User.role == "requester").first()
    if not agency or not requester:
        return

    now = datetime.now(timezone.utc)
    priorities = ["low", "normal", "high", "urgent"]
    statuses = ["new", "triaged", "assigned", "in_progress", "resolved", "closed"]
    intents = ["refund", "inventory_sync", "check_in_issue", "special_request"]

    print(f"Generating {count:,} bulk synthetic tickets...")
    batch_size = 2000
    for batch_idx in range(0, count, batch_size):
        current_batch = min(batch_size, count - batch_idx)
        records = [
            {
                "ref": f"BULK-{batch_idx + i + 1:07d}",
                "agency_id": agency.id,
                "requester_id": requester.id,
                "tboh": f"TBOH-{(100000 + ((batch_idx + i) % 800000))}",
                "title": f"Bulk synthetic ticket #{batch_idx + i + 1}",
                "description": "Synthetic high-volume stress testing payload for streaming CSV export evaluation.",
                "priority": priorities[(batch_idx + i) % len(priorities)],
                "status": statuses[(batch_idx + i) % len(statuses)],
                "intent": intents[(batch_idx + i) % len(intents)],
                "region": agency.region,
                "queue": "triage",
                "created_at": now - timedelta(hours=(batch_idx + i) % 720),
                "updated_at": now,
            }
            for i in range(current_batch)
        ]
        db.bulk_insert_mappings(Ticket, records)
        db.commit()
    print(f"Successfully generated {count:,} bulk synthetic tickets.")


def reset_database() -> None:
    """Drops and recreates all database tables for a clean slate."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description="OpsDesk Synthetic Seed Data Generator (Phase 9 Final)")
    parser.add_argument("--reset", action="store_true", help="Drop and recreate all tables before seeding")
    parser.add_argument("--bulk", type=int, default=0, help="Generate N bulk tickets for load testing (e.g. 50000)")
    parser.add_argument("--full", action="store_true", help="Generate full 50,000 bulk tickets dataset")
    parser.add_argument("--fast", action="store_true", help="Generate core scenario dataset (~120 tickets)")
    args, _ = parser.parse_known_args()

    password = os.environ.get("OPSDESK_DEMO_PASSWORD", "DemoOpsDesk2026!")
    if len(password.encode("utf-8")) < 12 or len(password.encode("utf-8")) > 72:
        raise SystemExit(
            "Set OPSDESK_DEMO_PASSWORD to a password between 12 and 72 UTF-8 bytes before seeding."
        )

    if args.reset:
        print("Resetting database tables...")
        reset_database()
    else:
        Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        print("Seeding foundational personas, agencies, journeys A-E scenarios, and innovation gates...")
        seed(db, password)
        bulk_target = 50000 if args.full else args.bulk
        if bulk_target > 0:
            seed_bulk_tickets(db, bulk_target)

    print("Synthetic OpsDesk seed data is ready for demonstration and measurement.")
    print(f"Demo user accounts initialized with password: {password}")


if __name__ == "__main__":
    main()
