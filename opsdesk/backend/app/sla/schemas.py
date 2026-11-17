from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class SlaStatusRead(BaseModel):
    ticket_id: str
    window_minutes: int
    start_at: datetime
    due_at: datetime
    state: Literal["on_track", "at_risk", "breached"]
    urgency_score: int
    percent_consumed: float
    time_remaining_minutes: Optional[int] = None
    urgency_breakdown: Dict[str, Any] = Field(default_factory=dict)
    save_window_active: bool = False
    save_window_breach_minutes: Optional[int] = None


class SimulationClockAdvance(BaseModel):
    minutes: int = Field(..., ge=1, le=525600, description="Minutes to move the simulation clock forward")


class SimulationClockState(BaseModel):
    current_simulated_time: str
    offset_minutes: int


class EscalateRequest(BaseModel):
    reason_code: str = Field(..., min_length=2, max_length=50)
    note: str = Field(..., min_length=3)
    manager_id: Optional[str] = None


class EscalationRead(BaseModel):
    id: str
    ticket_id: str
    from_owner_id: Optional[str] = None
    from_owner_name: Optional[str] = None
    manager_id: Optional[str] = None
    manager_name: Optional[str] = None
    reason_code: str
    note: Optional[str] = None
    created_at: datetime
    returned_at: Optional[datetime] = None


class ReturnEscalationRequest(BaseModel):
    note: Optional[str] = None


class RegionHolidayCreate(BaseModel):
    region: str = Field(..., min_length=2, max_length=80)
    date_value: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    label: str = Field(..., min_length=2, max_length=80)


class RegionHolidayRead(BaseModel):
    id: str
    region: str
    date_value: str
    label: str
    created_at: datetime
