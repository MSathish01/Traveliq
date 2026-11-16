from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError, NotFoundError
from opsdesk.backend.app.core.models import AuditEvent, OutboxMessage, SideConversation, SideMessage, SideRecipient, Ticket, User

router = APIRouter(prefix="/conversations")


@router.get("/tickets/{ticket_id}")
def list_conversations(ticket_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    if user.role == "requester" and ticket.requester_id != user.id:
        raise ForbiddenError("You cannot access this ticket conversation")
    rows = db.query(SideConversation).filter(SideConversation.ticket_id == ticket_id).all()
    return [{"id": row.id, "kind": row.kind, "subject": row.subject, "status": row.status, "created_at": row.created_at.isoformat()} for row in rows]


@router.post("/tickets/{ticket_id}")
def create_conversation(ticket_id: str, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise NotFoundError("Ticket not found")
    row = SideConversation(ticket_id=ticket_id, kind=payload.get("kind", "supplier"), subject=payload.get("subject", "Supplier follow-up"), created_by=user.id)
    db.add(row)
    db.commit()
    db.refresh(row)
    for recipient in payload.get("recipients", [])[:10]:
        db.add(SideRecipient(conversation_id=row.id, kind=recipient.get("kind", "external_email"), value=str(recipient.get("value", "")), active=True))
    db.add(AuditEvent(actor_id=user.id, action="conversation.create", object_type="side_conversation", object_id=row.id, metadata_json={"ticket_id": ticket_id}))
    db.commit()
    return {"id": row.id, "status": "created"}


@router.post("/{conversation_id}/messages")
def add_message(conversation_id: str, payload: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = db.query(SideConversation).filter(SideConversation.id == conversation_id).first()
    if conversation is None:
        raise NotFoundError("Conversation not found")
    message = SideMessage(conversation_id=conversation_id, visibility=payload.get("visibility", "internal"), body=payload.get("body", ""), author_id=user.id)
    db.add(message)
    if payload.get("visibility") == "external":
        recipients = db.query(SideRecipient).filter(SideRecipient.conversation_id == conversation_id, SideRecipient.active.is_(True)).all()
        for recipient in recipients:
            db.add(OutboxMessage(conversation_id=conversation_id, recipient=recipient.value, payload={"body": payload.get("body", "")}, status="queued"))
    db.add(AuditEvent(actor_id=user.id, action="conversation.message", object_type="side_message", object_id=message.id, metadata_json={"conversation_id": conversation_id}))
    db.commit()
    return {"status": "sent"}


@router.get("/{conversation_id}/outbox")
def list_outbox(conversation_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = db.query(SideConversation).filter(SideConversation.id == conversation_id).first()
    if conversation is None:
        raise NotFoundError("Conversation not found")
    rows = db.query(OutboxMessage).filter(OutboxMessage.conversation_id == conversation_id).all()
    return [{"id": row.id, "recipient": row.recipient, "status": row.status, "payload": row.payload} for row in rows]
