import re
from typing import Dict, List, Tuple
from opsdesk.backend.app.core.config import settings

INTENT_KEYWORDS: Dict[str, List[str]] = {
    "refund": [
        "refund",
        "refunds",
        "refunded",
        "not credited",
        "money back",
        "credit note",
        "refund delay",
        "return funds",
        "payment return",
        "reimbursement",
        "chargeback",
    ],
    "cancellation": [
        "cancel",
        "cancels",
        "cancellation",
        "cancellations",
        "cancelling",
        "void booking",
        "cancelled trip",
        "drop reservation",
        "terminate booking",
    ],
    "amendment": [
        "change date",
        "change dates",
        "modify booking",
        "name change",
        "amend",
        "amendment",
        "reschedule",
        "update passenger",
    ],
    "voucher_confirmation": [
        "voucher",
        "confirmation not received",
        "missing voucher",
        "booking voucher",
        "confirmation voucher",
        "no confirmation email",
    ],
    "payment_issue": [
        "payment failed",
        "double charge",
        "payment error",
        "card declined",
        "transaction failed",
        "gateway error",
        "charged twice",
    ],
    "inventory_sync": [
        "room not available",
        "rate mismatch",
        "stock",
        "inventory error",
        "overbooked",
        "no room",
        "sold out rate",
    ],
    "supplier_issue": [
        "supplier not responding",
        "supplier confirmation",
        "hotel not responding",
        "airline not responding",
        "partner unreachable",
        "supplier delay",
    ],
    "check_in_issue": [
        "guest at hotel",
        "check-in refused",
        "check in refused",
        "hotel denies booking",
        "guest stranded",
        "reception refused",
        "cannot check in",
    ],
    "special_request": [
        "extra bed",
        "late arrival",
        "dietary",
        "high floor",
        "honeymoon",
        "early check-in",
        "wheelchair",
        "accessible room",
    ],
}


def suggest_intent(
    title: str,
    description: str,
    tboh: str | None = None,
) -> Dict[str, object]:
    """Suggests an intent from title and description using weighted keyword heuristics."""
    text_title = (title or "").lower()
    text_desc = (description or "").lower()
    combined_text = f"{text_title} {text_desc}"

    scores: Dict[str, float] = {intent: 0.0 for intent in settings.INTENTS}

    for intent, keywords in INTENT_KEYWORDS.items():
        score = 0.0
        for kw in keywords:
            pattern = re.compile(rf"\b{re.escape(kw.lower())}\b", re.IGNORECASE)
            # Title matches carry 2.5x weight
            if pattern.search(text_title):
                score += 2.5
            # Description matches carry 1.0x weight
            if pattern.search(text_desc):
                score += 1.0
        scores[intent] = score

    # Check-in emergency signal: if check-in terms appear, give check_in_issue a boost
    if "guest" in combined_text and ("reception" in combined_text or "hotel" in combined_text or "arrived" in combined_text):
        scores["check_in_issue"] += 2.0

    total_score = sum(scores.values())

    if total_score <= 0.0:
        return {
            "intent": "other",
            "confidence": 0.0,
            "is_uncertain": True,
            "scores": {k: 0.0 for k in settings.INTENTS},
            "source": "fallback",
        }

    # Find highest scoring intent
    best_intent, best_score = max(scores.items(), key=lambda item: item[1])
    confidence = round(best_score / total_score, 2)

    # Uncertainty threshold < 0.50
    if confidence < 0.50:
        return {
            "intent": "other",
            "suggested_candidate": best_intent,
            "confidence": confidence,
            "is_uncertain": True,
            "scores": scores,
            "source": "uncertain",
        }

    return {
        "intent": best_intent,
        "confidence": confidence,
        "is_uncertain": False,
        "scores": scores,
        "source": "rule_heuristic",
    }

