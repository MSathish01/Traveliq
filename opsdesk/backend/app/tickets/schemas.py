from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TicketCreate(BaseModel):
    agency_id: str
    requester_id: str | None = None
    tboh: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    priority: str = "normal"
    intent: str = "other"
    region: str = "unknown"
    check_in_at: datetime | None = None
    lcd_at: datetime | None = None
    queue: str = "triage"
    owner_id: str | None = None
    source: str = "web_form"


class TicketStatusUpdate(BaseModel):
    status: str
    actor_id: str | None = None


class TicketAssignment(BaseModel):
    owner_id: str | None
    queue: str | None = None


class TicketLinkCreate(BaseModel):
    linked_ticket_id: str
    rule: str = "manual"
    strength: str = "medium"
    similarity: float | None = None
    created_by: str | None = None


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ref: str
    agency_id: str
    requester_id: str
    tboh: str
    title: str
    description: str
    priority: str
    intent: str
    intent_source: str
    region: str
    status: str
    owner_id: str | None
    owner_name: str | None = None
    queue: str
    routing_reason: str | None = None
    check_in_at: datetime | None
    lcd_at: datetime | None
    due_at: datetime | None
    sla_state: str | None = None
    sla_time_remaining_minutes: int | None = None
    urgency_score: int = 0
    urgency_breakdown: dict = Field(default_factory=dict)
    save_window_active: bool = False
    save_window_breach_minutes: int | None = None
    source: str = "web_form"
    intake_status: str = "cleared"
    intake_score: int = 0
    intake_color: str = "green"
    intake_reasons: list[str] = Field(default_factory=list)
    ack_sent: bool = False
    ack_skipped_reason: str | None = None
    themes: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None
    # T9: Archival fields
    archived: bool = False
    archived_at: datetime | None = None


class TicketLinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_id: str
    linked_ticket_id: str
    rule: str
    strength: str
    similarity: float | None = None
    created_by: str | None = None
    created_at: datetime
    linked_ref: str | None = None
    linked_title: str | None = None
    linked_tboh: str | None = None
    linked_status: str | None = None
    linked_priority: str | None = None
    linked_intent: str | None = None


class TimelineEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_id: str
    actor_id: str | None
    type: str
    summary: str
    metadata_json: dict
    created_at: datetime
