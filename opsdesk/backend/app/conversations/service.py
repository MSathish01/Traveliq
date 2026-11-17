import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from opsdesk.backend.app.conversations.schemas import (
    RecipientCreate,
    TicketTransferResponse,
    TransferReviewItem,
)
from opsdesk.backend.app.core.models import (
    AuditEvent,
    OutboxMessage,
    SideConversation,
    SideMessage,
    SideRecipient,
    Ticket,
    TimelineEvent,
    TransferReview,
    User,
)

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def validate_recipient_data(db: Session, kind: str, value: str) -> str:
    """Validates recipient kind and value, returning clean value."""
    if kind == "external_email":
        cleaned = value.strip().lower()
        if not EMAIL_REGEX.match(cleaned):
            raise ValueError(f"Invalid email address '{value}' for external recipient.")
        return cleaned
    elif kind == "internal_user":
        cleaned = value.strip()
        user = db.query(User).filter((User.id == cleaned) | (User.email == cleaned.lower())).first()
        if not user:
            raise ValueError(f"Internal user '{value}' not found in the system.")
        return user.id
    elif kind == "role_ref":
        cleaned = value.strip().lower()
        allowed = {"ticket_owner", "escalation_manager"}
        if cleaned not in allowed:
            raise ValueError(f"Unsupported role_ref '{value}'. Allowed: {', '.join(allowed)}")
        return cleaned
    else:
        raise ValueError(f"Unsupported recipient kind '{kind}'.")


def resolve_recipient_details(db: Session, recipient: SideRecipient, ticket: Ticket) -> Tuple[Optional[str], str]:
    """Resolves recipient into (resolved_value, display_name)."""
    if recipient.kind == "external_email":
        return recipient.value, recipient.value
    elif recipient.kind == "internal_user":
        user = db.query(User).filter(User.id == recipient.value).first()
        if user:
            return user.email, f"{user.name} ({user.role})"
        return recipient.value, f"User {recipient.value}"
    elif recipient.kind == "role_ref":
        if recipient.value == "ticket_owner":
            if ticket.owner_id:
                owner = db.query(User).filter(User.id == ticket.owner_id).first()
                if owner:
                    return owner.email, f"{owner.name} [Ticket Owner]"
            return None, "Unassigned [Ticket Owner]"
        elif recipient.value == "escalation_manager":
            return None, "Escalation Desk [Role Ref]"
        return recipient.value, f"Role: {recipient.value}"
    return recipient.value, recipient.value


def create_side_conversation(
    db: Session,
    ticket: Ticket,
    kind: str,
    subject: str,
    recipients: List[RecipientCreate],
    creator: User,
) -> SideConversation:
    conv = SideConversation(
        ticket_id=ticket.id,
        kind=kind,
        subject=subject,
        created_by=creator.id,
        status="active",
    )
    db.add(conv)
    db.flush()

    for r in recipients:
        cleaned_val = validate_recipient_data(db, r.kind, r.value)
        rec_row = SideRecipient(
            conversation_id=conv.id,
            kind=r.kind,
            value=cleaned_val,
            active=True,
        )
        db.add(rec_row)

    # Timeline event
    tl = TimelineEvent(
        ticket_id=ticket.id,
        actor_id=creator.id,
        type="conversation.created",
        summary=f"Side conversation '{subject}' ({kind}) created with {len(recipients)} recipient(s).",
        metadata_json={
            "conversation_id": conv.id,
            "kind": kind,
            "subject": subject,
            "recipients_count": len(recipients),
        },
    )
    db.add(tl)

    # Audit event
    audit = AuditEvent(
        actor_id=creator.id,
        action="conversation.create",
        object_type="side_conversation",
        object_id=conv.id,
        metadata_json={"ticket_id": ticket.id, "subject": subject, "kind": kind},
    )
    db.add(audit)

    db.commit()
    db.refresh(conv)
    return conv


def add_recipient_to_conversation(
    db: Session,
    conversation: SideConversation,
    ticket: Ticket,
    kind: str,
    value: str,
    actor: User,
) -> SideRecipient:
    cleaned = validate_recipient_data(db, kind, value)

    # Check if existing active recipient
    existing = (
        db.query(SideRecipient)
        .filter(
            SideRecipient.conversation_id == conversation.id,
            SideRecipient.kind == kind,
            SideRecipient.value == cleaned,
            SideRecipient.active.is_(True),
        )
        .first()
    )
    if existing:
        return existing

    rec = SideRecipient(
        conversation_id=conversation.id,
        kind=kind,
        value=cleaned,
        active=True,
    )
    db.add(rec)

    # Timeline & Audit
    tl = TimelineEvent(
        ticket_id=ticket.id,
        actor_id=actor.id,
        type="conversation.recipient_added",
        summary=f"Added recipient '{cleaned}' ({kind}) to side conversation '{conversation.subject}'.",
        metadata_json={"conversation_id": conversation.id, "kind": kind, "value": cleaned},
    )
    db.add(tl)

    audit = AuditEvent(
        actor_id=actor.id,
        action="conversation.recipient_added",
        object_type="side_recipient",
        object_id=rec.id,
        metadata_json={"conversation_id": conversation.id, "kind": kind, "value": cleaned},
    )
    db.add(audit)

    db.commit()
    db.refresh(rec)
    return rec


def deactivate_recipient(
    db: Session,
    conversation: SideConversation,
    ticket: Ticket,
    recipient_id: str,
    actor: User,
) -> None:
    rec = (
        db.query(SideRecipient)
        .filter(
            SideRecipient.id == recipient_id,
            SideRecipient.conversation_id == conversation.id,
        )
        .first()
    )
    if not rec:
        raise ValueError("Recipient not found in this side conversation.")

    rec.active = False

    tl = TimelineEvent(
        ticket_id=ticket.id,
        actor_id=actor.id,
        type="conversation.recipient_removed",
        summary=f"Removed recipient '{rec.value}' ({rec.kind}) from '{conversation.subject}'.",
        metadata_json={"conversation_id": conversation.id, "recipient_id": rec.id},
    )
    db.add(tl)

    audit = AuditEvent(
        actor_id=actor.id,
        action="conversation.recipient_removed",
        object_type="side_recipient",
        object_id=rec.id,
        metadata_json={"conversation_id": conversation.id},
    )
    db.add(audit)

    db.commit()


def add_side_message(
    db: Session,
    conversation: SideConversation,
    ticket: Ticket,
    visibility: str,
    body: str,
    author: User,
) -> Tuple[SideMessage, List[OutboxMessage]]:
    if visibility not in {"internal", "external"}:
        raise ValueError("Visibility must be either 'internal' or 'external'.")

    active_recipients = (
        db.query(SideRecipient)
        .filter(SideRecipient.conversation_id == conversation.id, SideRecipient.active.is_(True))
        .all()
    )

    if visibility == "external" and len(active_recipients) == 0:
        raise ValueError("External replies require at least one active recipient in this side conversation.")

    msg = SideMessage(
        conversation_id=conversation.id,
        visibility=visibility,
        body=body,
        author_id=author.id,
    )
    db.add(msg)
    db.flush()

    outbox_items: List[OutboxMessage] = []

    # Internal notes NEVER reach the outbox (OT11)
    if visibility == "external":
        for rec in active_recipients:
            resolved_dest, _ = resolve_recipient_details(db, rec, ticket)
            dest = resolved_dest or rec.value

            # Simulated delivery: if address contains "fail" or "bounce" or "error", simulate failure
            is_failure = any(term in dest.lower() for term in ["fail", "bounce", "error"])
            status = "failed" if is_failure else "delivered"
            error_msg = "Simulated delivery failure: MX host unreachable or mailbox rejected." if is_failure else None
            sent_time = None if is_failure else utcnow()

            outbox = OutboxMessage(
                conversation_id=conversation.id,
                message_id=msg.id,
                recipient=dest,
                status=status,
                payload={
                    "subject": conversation.subject,
                    "body": body,
                    "kind": conversation.kind,
                    "author_id": author.id,
                    "recipient_kind": rec.kind,
                    "original_value": rec.value,
                },
                attempts=1,
                error=error_msg,
                sent_at=sent_time,
            )
            db.add(outbox)
            outbox_items.append(outbox)

    # Timeline event
    if visibility == "internal":
        summary = f"Internal note added to '{conversation.subject}' by {author.name}."
        tl_type = "conversation.note_added"
    else:
        summary = f"External reply dispatched to {len(active_recipients)} recipient(s) on '{conversation.subject}'."
        tl_type = "conversation.reply_sent"

    tl = TimelineEvent(
        ticket_id=ticket.id,
        actor_id=author.id,
        type=tl_type,
        summary=summary,
        metadata_json={
            "conversation_id": conversation.id,
            "visibility": visibility,
            "message_id": msg.id,
            "outbox_count": len(outbox_items),
        },
    )
    db.add(tl)

    audit = AuditEvent(
        actor_id=author.id,
        action=f"conversation.{visibility}_message",
        object_type="side_message",
        object_id=msg.id,
        metadata_json={"conversation_id": conversation.id, "visibility": visibility},
    )
    db.add(audit)

    db.commit()
    db.refresh(msg)
    for ob in outbox_items:
        db.refresh(ob)
    return msg, outbox_items


def retry_outbox_message(db: Session, outbox_id: str, actor: User) -> OutboxMessage:
    outbox = db.query(OutboxMessage).filter(OutboxMessage.id == outbox_id).first()
    if not outbox:
        raise ValueError("Outbox message not found.")

    if outbox.status == "delivered":
        return outbox

    outbox.attempts += 1
    if outbox.attempts > 3:
        outbox.status = "failed"
        outbox.error = f"Maximum retry limit reached ({outbox.attempts} attempts). Delivery permanently failed."
    else:
        # If recipient has 'permanent_fail', keep failing
        if "permanent_fail" in outbox.recipient.lower():
            outbox.status = "failed"
            outbox.error = "Simulated permanent delivery failure: Address blacklisted."
        else:
            outbox.status = "delivered"
            outbox.error = None
            outbox.sent_at = utcnow()

    db.add(
        AuditEvent(
            actor_id=actor.id,
            action="outbox.retry",
            object_type="outbox",
            object_id=outbox.id,
            metadata_json={"attempts": outbox.attempts, "status": outbox.status},
        )
    )
    db.commit()
    db.refresh(outbox)
    return outbox


def transfer_ticket_and_review(
    db: Session,
    ticket: Ticket,
    new_owner_id: str,
    note: Optional[str],
    actor: User,
) -> TicketTransferResponse:
    """Transfers ticket ownership, re-checks and reviews recipients on all active side conversations (OT10)."""
    new_owner = db.query(User).filter(User.id == new_owner_id).first()
    if not new_owner:
        raise ValueError(f"Agent/User with ID '{new_owner_id}' not found.")

    previous_owner_id = ticket.owner_id
    previous_owner = db.query(User).filter(User.id == previous_owner_id).first() if previous_owner_id else None
    previous_owner_name = previous_owner.name if previous_owner else "Unassigned"

    # Fetch all active side conversations for this ticket
    convs = (
        db.query(SideConversation)
        .filter(SideConversation.ticket_id == ticket.id, SideConversation.status == "active")
        .all()
    )

    review_items: List[TransferReviewItem] = []

    for conv in convs:
        recipients = (
            db.query(SideRecipient)
            .filter(SideRecipient.conversation_id == conv.id, SideRecipient.active.is_(True))
            .all()
        )

        before_list: List[Dict[str, Any]] = []
        after_list: List[Dict[str, Any]] = []
        notes: List[str] = []

        # Snapshot before state (with previous owner resolution)
        for r in recipients:
            b_val, b_name = resolve_recipient_details(db, r, ticket)
            before_list.append({
                "id": r.id,
                "kind": r.kind,
                "value": r.value,
                "resolved_value": b_val,
                "display_name": b_name,
            })

        # Temporarily assign new owner to evaluate after state
        ticket.owner_id = new_owner.id

        # Snapshot after state
        for r in recipients:
            a_val, a_name = resolve_recipient_details(db, r, ticket)
            
            if r.kind == "external_email":
                change_note = f"External recipient '{r.value}' remains unchanged."
            elif r.kind == "internal_user":
                if previous_owner_id and str(r.value) == str(previous_owner_id):
                    change_note = f"Internal user '{a_name}' remains unchanged (flagged as previous owner)."
                else:
                    change_note = f"Internal user '{a_name}' remains unchanged."
            elif r.kind == "role_ref" and r.value == "ticket_owner":
                change_note = f"Role-bound recipient 'ticket_owner' re-resolved from {previous_owner_name} to {new_owner.name}."
            else:
                change_note = f"Recipient '{r.value}' updated."

            notes.append(change_note)
            after_list.append({
                "id": r.id,
                "kind": r.kind,
                "value": r.value,
                "resolved_value": a_val,
                "display_name": a_name,
                "note": change_note,
            })

        # Save TransferReview record
        tr_record = TransferReview(
            ticket_id=ticket.id,
            conversation_id=conv.id,
            before={"recipients": before_list},
            after={"recipients": after_list, "notes": notes},
            applied_at=utcnow(),
        )
        db.add(tr_record)

        review_items.append(
            TransferReviewItem(
                conversation_id=conv.id,
                conversation_subject=conv.subject,
                before_recipients=before_list,
                after_recipients=after_list,
                notes=notes,
            )
        )

    # Officially update ticket
    ticket.owner_id = new_owner.id
    ticket.queue = "assigned"

    transfer_summary = (
        f"Ticket transferred from {previous_owner_name} to {new_owner.name} by {actor.name}. "
        f"Recipient review performed across {len(convs)} conversation(s)."
    )
    if note:
        transfer_summary += f" Note: {note}"

    tl = TimelineEvent(
        ticket_id=ticket.id,
        actor_id=actor.id,
        type="ticket.transferred",
        summary=transfer_summary,
        metadata_json={
            "previous_owner_id": previous_owner_id,
            "previous_owner_name": previous_owner_name,
            "new_owner_id": new_owner.id,
            "new_owner_name": new_owner.name,
            "note": note,
            "conversations_reviewed": len(review_items),
        },
    )
    db.add(tl)

    audit = AuditEvent(
        actor_id=actor.id,
        action="ticket.transferred",
        object_type="ticket",
        object_id=ticket.id,
        metadata_json={
            "previous_owner_id": previous_owner_id,
            "new_owner_id": new_owner.id,
            "conversations_reviewed": len(review_items),
        },
    )
    db.add(audit)

    db.commit()
    db.refresh(ticket)

    return TicketTransferResponse(
        ticket_id=ticket.id,
        previous_owner_id=previous_owner_id,
        previous_owner_name=previous_owner_name,
        new_owner_id=new_owner.id,
        new_owner_name=new_owner.name,
        note=note,
        reviews=review_items,
    )
