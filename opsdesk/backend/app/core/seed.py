import uuid

from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.security import hash_password
from opsdesk.backend.app.core.models import Agency, Ticket, User


def seed_demo_data(db: Session) -> dict:
    agencies = [
        {"name": "Alpha Travel", "region": "South-East Asia", "country": "SG", "tier": "gold"},
        {"name": "BlueJet Agency", "region": "Europe", "country": "FR", "tier": "standard"},
        {"name": "Pacific Horizon", "region": "Middle East", "country": "UAE", "tier": "silver"},
    ]
    created_agencies = []
    for item in agencies:
        agency = db.query(Agency).filter(Agency.name == item["name"]).first()
        if agency is None:
            agency = Agency(**item)
            db.add(agency)
            db.commit()
            db.refresh(agency)
        created_agencies.append(agency)

    roles = [
        ("requester", "Requester One", "requester@example.test", created_agencies[0].id),
        ("agent", "Asha Agent", "agent@example.test", created_agencies[0].id),
        ("escalation_manager", "Maya Manager", "manager@example.test", created_agencies[0].id),
        ("lead", "Lead Ops", "lead@example.test", created_agencies[1].id),
        ("admin", "Admin Ops", "admin@example.test", created_agencies[2].id),
    ]
    users = {}
    for role, name, email, agency_id in roles:
        user = db.query(User).filter(User.email == email).first()
        if user is None:
            user = User(name=name, email=email, password_hash=hash_password("demo123"), role=role, agency_id=agency_id, regions=["South-East Asia", "Europe", "Middle East"], active=True)
            db.add(user)
            db.commit()
            db.refresh(user)
        users[role] = user

    if not db.query(Ticket).count():
        ticket = Ticket(
            ref="OPS-1001",
            agency_id=created_agencies[0].id,
            requester_id=users["requester"].id,
            tboh="TBOH-100245",
            title="Refund request after flight change",
            description="Customer reports refund not processed after flight change.",
            priority="high",
            intent="refund",
            region="South-East Asia",
            status="open",
            owner_id=users["agent"].id,
            queue="assigned",
        )
        db.add(ticket)
        db.commit()

    return {"agencies": len(created_agencies), "users": len(users)}
