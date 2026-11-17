from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.conversations.schemas import (
    OutboxItemRead,
    RecipientCreate,
    RecipientRead,
    SideConversationCreate,
    SideConversationRead,
    SideMessageCreate,
    SideMessageRead,
)
from opsdesk.backend.app.conversations.service import (
    add_recipient_to_conversation,
    add_side_message,
    create_side_conversation,
    deactivate_recipient,
    resolve_recipient_details,
    retry_outbox_message,
)
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError, NotFoundError
from opsdesk.backend.app.core.models import (
    OutboxMessage,
    SideConversation,
    SideMessage,
    SideRecipient,
    Ticket,
    TransferReview,
    User,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


def _check_ticket_access(ticket: Ticket, user: User) -> None:
    if user.role == "requester":
        if user.agency_id and ticket.agency_id != user.agency_id:
            raise ForbiddenError("Access forbidden to tickets of other agencies.")
        if not user.agency_id and ticket.requester_id != user.id:
            raise ForbiddenError("Access forbidden to this ticket.")


def _format_conversation_read(conv: SideConversation, ticket: Ticket, user: User, db: Session) -> SideConversationRead:
    # Recipients
    rec_rows = (
        db.query(SideRecipient)
        .filter(SideRecipient.conversation_id == conv.id, SideRecipient.active.is_(True))
        .order_by(SideRecipient.created_at.asc())
        .all()
    )
    recipients: List[RecipientRead] = []
    for r in rec_rows:
        res_val, disp_name = resolve_recipient_details(db, r, ticket)
        recipients.append(
            RecipientRead(
                id=r.id,
                conversation_id=r.conversation_id,
                kind=r.kind,
                value=r.value,
                resolved_value=res_val,
                display_name=disp_name,
                active=r.active,
                created_at=r.created_at,
            )
        )

    # Messages (OT11: Requesters NEVER see internal notes)
    msg_query = db.query(SideMessage).filter(SideMessage.conversation_id == conv.id)
    if user.role == "requester":
        msg_query = msg_query.filter(SideMessage.visibility == "external")

    msg_rows = msg_query.order_by(SideMessage.created_at.asc()).all()
    messages: List[SideMessageRead] = []
    for m in msg_rows:
        author = db.query(User).filter(User.id == m.author_id).first() if m.author_id else None
        messages.append(
            SideMessageRead(
                id=m.id,
                conversation_id=m.conversation_id,
                visibility=m.visibility,
                body=m.body,
                author_id=m.author_id,
                author_name=author.name if author else "System",
                created_at=m.created_at,
            )
        )

    # Outbox items
    ob_rows = (
        db.query(OutboxMessage)
        .filter(OutboxMessage.conversation_id == conv.id)
        .order_by(OutboxMessage.created_at.asc())
        .all()
    )
    outbox_items = [
        OutboxItemRead(
            id=o.id,
            conversation_id=o.conversation_id,
            message_id=o.message_id,
            recipient=o.recipient,
            status=o.status,
            payload=o.payload or {},
            attempts=o.attempts,
            error=o.error,
            created_at=o.created_at,
            sent_at=o.sent_at,
        )
        for o in ob_rows
    ]

    creator = db.query(User).filter(User.id == conv.created_by).first() if conv.created_by else None

    return SideConversationRead(
        id=conv.id,
        ticket_id=conv.ticket_id,
        kind=conv.kind,
        subject=conv.subject,
        status=conv.status,
        created_by=conv.created_by,
        creator_name=creator.name if creator else "System",
        created_at=conv.created_at,
        recipients=recipients,
        messages=messages,
        outbox_items=outbox_items,
    )


@router.get("/tickets/{ticket_id}", response_model=List[SideConversationRead])
def list_conversations(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")
    _check_ticket_access(ticket, user)

    rows = (
        db.query(SideConversation)
        .filter(SideConversation.ticket_id == ticket_id)
        .order_by(SideConversation.created_at.asc())
        .all()
    )
    return [_format_conversation_read(row, ticket, user, db) for row in rows]


@router.post("/tickets/{ticket_id}", response_model=SideConversationRead, status_code=status.HTTP_201_CREATED)
def create_conversation_endpoint(
    ticket_id: str,
    payload: SideConversationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only internal agents may create side conversations.")

    try:
        conv = create_side_conversation(
            db=db,
            ticket=ticket,
            kind=payload.kind,
            subject=payload.subject,
            recipients=payload.recipients,
            creator=user,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return _format_conversation_read(conv, ticket, user, db)


@router.get("/{conversation_id}", response_model=SideConversationRead)
def get_conversation_endpoint(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = db.query(SideConversation).filter(SideConversation.id == conversation_id).first()
    if not conv:
        raise NotFoundError("Side conversation not found.")
    ticket = db.query(Ticket).filter(Ticket.id == conv.ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket associated with conversation not found.")
    _check_ticket_access(ticket, user)

    return _format_conversation_read(conv, ticket, user, db)


@router.post("/{conversation_id}/recipients", response_model=RecipientRead, status_code=status.HTTP_201_CREATED)
def add_recipient_endpoint(
    conversation_id: str,
    payload: RecipientCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = db.query(SideConversation).filter(SideConversation.id == conversation_id).first()
    if not conv:
        raise NotFoundError("Side conversation not found.")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents may modify side conversation recipients.")
    ticket = db.query(Ticket).filter(Ticket.id == conv.ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")

    try:
        rec = add_recipient_to_conversation(
            db=db,
            conversation=conv,
            ticket=ticket,
            kind=payload.kind,
            value=payload.value,
            actor=user,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    res_val, disp_name = resolve_recipient_details(db, rec, ticket)
    return RecipientRead(
        id=rec.id,
        conversation_id=rec.conversation_id,
        kind=rec.kind,
        value=rec.value,
        resolved_value=res_val,
        display_name=disp_name,
        active=rec.active,
        created_at=rec.created_at,
    )


@router.delete("/{conversation_id}/recipients/{recipient_id}")
def remove_recipient_endpoint(
    conversation_id: str,
    recipient_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = db.query(SideConversation).filter(SideConversation.id == conversation_id).first()
    if not conv:
        raise NotFoundError("Side conversation not found.")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents may modify side conversation recipients.")
    ticket = db.query(Ticket).filter(Ticket.id == conv.ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")

    try:
        deactivate_recipient(db, conv, ticket, recipient_id, actor=user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"status": "recipient_removed"}


@router.post("/{conversation_id}/messages", response_model=SideMessageRead, status_code=status.HTTP_201_CREATED)
def add_message_endpoint(
    conversation_id: str,
    payload: SideMessageCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = db.query(SideConversation).filter(SideConversation.id == conversation_id).first()
    if not conv:
        raise NotFoundError("Side conversation not found.")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents may participate in side conversations.")
    ticket = db.query(Ticket).filter(Ticket.id == conv.ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")

    try:
        msg, _ = add_side_message(
            db=db,
            conversation=conv,
            ticket=ticket,
            visibility=payload.visibility,
            body=payload.body,
            author=user,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return SideMessageRead(
        id=msg.id,
        conversation_id=msg.conversation_id,
        visibility=msg.visibility,
        body=msg.body,
        author_id=msg.author_id,
        author_name=user.name,
        created_at=msg.created_at,
    )


@router.get("/{conversation_id}/outbox", response_model=List[OutboxItemRead])
def list_outbox_endpoint(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = db.query(SideConversation).filter(SideConversation.id == conversation_id).first()
    if not conv:
        raise NotFoundError("Side conversation not found.")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only internal agents may inspect the outbox.")

    rows = (
        db.query(OutboxMessage)
        .filter(OutboxMessage.conversation_id == conversation_id)
        .order_by(OutboxMessage.created_at.asc())
        .all()
    )
    return [
        OutboxItemRead(
            id=o.id,
            conversation_id=o.conversation_id,
            message_id=o.message_id,
            recipient=o.recipient,
            status=o.status,
            payload=o.payload or {},
            attempts=o.attempts,
            error=o.error,
            created_at=o.created_at,
            sent_at=o.sent_at,
        )
        for o in rows
    ]


@router.post("/outbox/{outbox_id}/retry", response_model=OutboxItemRead)
def retry_outbox_endpoint(
    outbox_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only agents may trigger outbox retries.")

    try:
        updated = retry_outbox_message(db, outbox_id, actor=user)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return OutboxItemRead(
        id=updated.id,
        conversation_id=updated.conversation_id,
        message_id=updated.message_id,
        recipient=updated.recipient,
        status=updated.status,
        payload=updated.payload or {},
        attempts=updated.attempts,
        error=updated.error,
        created_at=updated.created_at,
        sent_at=updated.sent_at,
    )


@router.get("/tickets/{ticket_id}/transfer-reviews")
def get_transfer_reviews_endpoint(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise NotFoundError("Ticket not found.")
    _check_ticket_access(ticket, user)

    reviews = (
        db.query(TransferReview)
        .filter(TransferReview.ticket_id == ticket_id)
        .order_by(TransferReview.applied_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "ticket_id": r.ticket_id,
            "conversation_id": r.conversation_id,
            "before": r.before,
            "after": r.after,
            "applied_at": r.applied_at.isoformat(),
        }
        for r in reviews
    ]


@router.get("/{conversation_id}/recipients/check")
def pre_send_recipients_check(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """
    Phase 8B: Pre-send validation check.
    Warns agent if any recipient is inactive or was replaced/flagged during a previous transfer.
    """
    conv = db.query(SideConversation).filter(SideConversation.id == conversation_id).first()
    if not conv:
        raise NotFoundError("Side conversation not found.")
    if user.role not in {"agent", "lead", "admin", "escalation_manager"}:
        raise ForbiddenError("Only operational roles can perform recipient pre-send checks.")

    recipients = (
        db.query(SideRecipient)
        .filter(SideRecipient.conversation_id == conversation_id)
        .all()
    )

    # Check transfer reviews for this conversation or ticket
    transfer_reviews = (
        db.query(TransferReview)
        .filter(
            (TransferReview.conversation_id == conversation_id)
            | (TransferReview.ticket_id == conv.ticket_id)
        )
        .all()
    )

    flagged_transfer_values = set()
    for tr in transfer_reviews:
        after_data = tr.after or {}
        for r_item in after_data.get("recipients", []):
            note = str(r_item.get("note", "")).lower()
            if "flagged" in note or "previous" in note or "transferred" in note:
                flagged_transfer_values.add(str(r_item.get("value", "")).lower())
                flagged_transfer_values.add(str(r_item.get("id", "")))
        for note in after_data.get("notes", []):
            note_str = str(note).lower()
            if "flagged" in note_str or "previous" in note_str:
                for r in recipients:
                    if r.value.lower() in note_str:
                        flagged_transfer_values.add(r.value.lower())

    warnings = []
    for r in recipients:
        if not r.active:
            warnings.append({
                "recipient_id": r.id,
                "value": r.value,
                "kind": r.kind,
                "type": "inactive_recipient",
                "message": f"Recipient '{r.value}' is currently marked inactive.",
            })
        elif r.value.lower() in flagged_transfer_values or str(r.id) in flagged_transfer_values:
            warnings.append({
                "recipient_id": r.id,
                "value": r.value,
                "kind": r.kind,
                "type": "flagged_previous_owner",
                "message": f"Recipient '{r.value}' was flagged as previous owner during ticket transfer.",
            })

    return {
        "conversation_id": conversation_id,
        "has_warnings": len(warnings) > 0,
        "warnings": warnings,
        "safe_to_send": True,  # Non-blocking advisory warning
    }
