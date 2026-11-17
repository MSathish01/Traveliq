from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class RecipientCreate(BaseModel):
    kind: Literal["external_email", "internal_user", "role_ref"]
    value: str = Field(..., min_length=1, max_length=200)


class RecipientRead(BaseModel):
    id: str
    conversation_id: str
    kind: str
    value: str
    resolved_value: Optional[str] = None
    display_name: Optional[str] = None
    active: bool
    created_at: datetime


class SideMessageCreate(BaseModel):
    visibility: Literal["internal", "external"] = "internal"
    body: str = Field(..., min_length=1)


class SideMessageRead(BaseModel):
    id: str
    conversation_id: str
    visibility: str
    body: str
    author_id: Optional[str] = None
    author_name: Optional[str] = None
    created_at: datetime


class OutboxItemRead(BaseModel):
    id: str
    conversation_id: Optional[str] = None
    message_id: Optional[str] = None
    recipient: str
    status: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    attempts: int
    error: Optional[str] = None
    created_at: datetime
    sent_at: Optional[datetime] = None


class SideConversationCreate(BaseModel):
    kind: Literal["supplier", "agency", "internal"] = "supplier"
    subject: str = Field(..., min_length=1, max_length=200)
    recipients: List[RecipientCreate] = Field(default_factory=list)


class SideConversationRead(BaseModel):
    id: str
    ticket_id: str
    kind: str
    subject: str
    status: str
    created_by: Optional[str] = None
    creator_name: Optional[str] = None
    created_at: datetime
    recipients: List[RecipientRead] = Field(default_factory=list)
    messages: List[SideMessageRead] = Field(default_factory=list)
    outbox_items: List[OutboxItemRead] = Field(default_factory=list)


class TicketTransferRequest(BaseModel):
    new_owner_id: str
    note: Optional[str] = None


class TransferReviewItem(BaseModel):
    conversation_id: str
    conversation_subject: str
    before_recipients: List[Dict[str, Any]]
    after_recipients: List[Dict[str, Any]]
    notes: List[str] = Field(default_factory=list)


class TicketTransferResponse(BaseModel):
    ticket_id: str
    previous_owner_id: Optional[str] = None
    previous_owner_name: Optional[str] = None
    new_owner_id: str
    new_owner_name: str
    note: Optional[str] = None
    reviews: List[TransferReviewItem] = Field(default_factory=list)
