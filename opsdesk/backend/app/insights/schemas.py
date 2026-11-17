from typing import List, Optional
from pydantic import BaseModel, Field


class ThemeRead(BaseModel):
    id: str
    name: str
    product_or_bug_link: Optional[str] = None


class ThemeUpdate(BaseModel):
    product_or_bug_link: Optional[str] = Field(None, max_length=255)


class TicketThemeCreate(BaseModel):
    theme_name: str = Field(..., min_length=1, max_length=80)


class SampleTicket(BaseModel):
    id: str
    ref: str
    title: str
    tboh: str
    priority: str
    status: str
    created_at: Optional[str] = None


class ThemeInsightItem(BaseModel):
    id: str
    name: str
    count_this_week: int
    count_last_week: int
    percent_change: float
    distinct_agencies_affected: int
    product_or_bug_link: Optional[str] = None
    sample_tickets: List[SampleTicket] = []


class InsightsSummaryResponse(BaseModel):
    themes: List[ThemeInsightItem]
    total_tickets_this_week: int
    total_tickets_last_week: int
    window_start: str
    window_end: str


class BacklogDraftResponse(BaseModel):
    title: str
    theme: str
    affected_agencies_count: int
    ticket_count: int
    sample_tickets: List[SampleTicket]
    problem_statement: str
    suggested_fix: str
    drafted_at: str
