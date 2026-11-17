from typing import Dict, Optional
from fastapi import APIRouter
from pydantic import BaseModel, Field

from opsdesk.backend.app.intent.service import suggest_intent

intent_router = APIRouter(prefix="/intents", tags=["Intent Classification"])


class IntentSuggestRequest(BaseModel):
    title: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    tboh: Optional[str] = None


class IntentSuggestResponse(BaseModel):
    intent: str
    confidence: float
    is_uncertain: bool
    source: str
    suggested_candidate: Optional[str] = None
    scores: Dict[str, float]


@intent_router.post("/suggest", response_model=IntentSuggestResponse)
def suggest_ticket_intent(payload: IntentSuggestRequest) -> IntentSuggestResponse:
    result = suggest_intent(
        title=payload.title,
        description=payload.description,
        tboh=payload.tboh,
    )
    return IntentSuggestResponse(**result)
