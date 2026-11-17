import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import func
from sqlalchemy.orm import Session

from opsdesk.backend.app.core.models import (
    Agency,
    AuditEvent,
    Ticket,
    TimelineEvent,
    User,
)
from opsdesk.backend.app.sla.service import get_current_time

# Phishing and spam triggers
SPAM_KEYWORDS = [
    "make money fast",
    "claim prize",
    "bitcoin",
    "casino",
    "free crypto",
    "wire funds",
    "lottery winner",
    "urgent wire transfer",
]

# Sensitive topic triggers that disqualify auto-acknowledgement
SENSITIVE_TOPICS = [
    "legal",
    "lawsuit",
    "attorney",
    "lawyer",
    "chargeback",
    "fraud investigation",
    "police",
    "court order",
    "regulatory complaint",
]

# Automated senders that should never receive an auto-reply
AUTOMATED_SENDERS = [
    "no-reply@",
    "noreply@",
    "mailer-daemon@",
    "bounce@",
    "automated@",
    "do-not-reply@",
]

# Hard blocklisted sender domains
BLOCKLISTED_DOMAINS = [
    "blocked_domain.com",
    "spammer.com",
    "phish-travel.org",
    "malicious-phish.biz",
]


def evaluate_smart_intake(
    db: Session,
    title: str,
    description: str,
    tboh: str,
    agency_id: str,
    requester_id: str,
    source: str = "web_form",
    now: Optional[datetime] = None,
) -> Tuple[int, str, List[str], Dict[str, int]]:
    """
    Phase 8C: Smart Intake Gate Deterministic Scoring Function.
    Calculates pure score (0 to 100) across 5 capped groups:
      1. Frequency (max 20 pts)
      2. Duplicate similarity (max 20 pts)
      3. Content heuristics (max 25 pts)
      4. Behaviour / Velocity (max 20 pts)
      5. Account verification (max 15 pts)

    Thresholds:
      0 to 30: Green (direct pass to routing)
      31 to 69: Yellow (flagged for review, but accessible)
      70 to 100: Red (held in intake review, paused from standard queue)

    Key Rules:
      - OT22: Repetition alone cannot exceed 40 pts (Freq 20 + Dup 20 = 40 max -> always Yellow, never Red alone).
      - Authenticated verified agencies capped at Yellow unless a hard rule fires.
      - Hard rules: blocklisted domains / malicious links -> 100 Red.
      - OT23 (Flood Rule): 5+ identical submissions in 5m holds surplus copies as Red, keeping first as canonical.
    """
    current_time = now or get_current_time()
    reasons: List[str] = []

    # Check requester email for hard blocklist
    requester = db.query(User).filter(User.id == requester_id).first()
    requester_email = (requester.email or "").lower() if requester else ""
    for blocked in BLOCKLISTED_DOMAINS:
        if blocked in requester_email:
            reasons.append(f"HARD_RULE_BLOCKLIST: Sender domain '{blocked}' is blocklisted")
            return 100, "red", reasons, {"blocklist": 100}

    # Check for explicit phishing or malware URLs
    combined_text = f"{title} {description}".lower()
    if re.search(r"https?://[^\s]*(phish|malware|evil-hack)[^\s]*", combined_text):
        reasons.append("HARD_RULE_MALICIOUS_LINK: Detected phishing / malware URL")
        return 100, "red", reasons, {"malicious_link": 100}

    # Check Flood Rule (OT23): rapid burst of identical submissions
    five_mins_ago = current_time - timedelta(minutes=5)
    identical_copies = (
        db.query(Ticket)
        .filter(
            Ticket.agency_id == agency_id,
            Ticket.tboh == tboh,
            Ticket.title == title,
            Ticket.created_at >= five_mins_ago,
        )
        .count()
    )

    if identical_copies >= 5:
        reasons.append(
            f"FLOOD_SURPLUS: Burst of {identical_copies} identical tickets detected in 5m; "
            "surplus copy held as Red (first copy canonical)."
        )
        return 85, "red", reasons, {"flood_rule": 85}

    # 1. Frequency Group (max 20 pts)
    fifteen_mins_ago = current_time - timedelta(minutes=15)
    recent_count = (
        db.query(Ticket)
        .filter(
            Ticket.agency_id == agency_id,
            Ticket.created_at >= fifteen_mins_ago,
        )
        .count()
    )
    if recent_count >= 4:
        freq_pts = 20
        reasons.append(f"HIGH_FREQUENCY: {recent_count} tickets from agency in past 15 minutes (+20)")
    elif recent_count >= 2:
        freq_pts = 10
        reasons.append(f"MODERATE_FREQUENCY: {recent_count} tickets from agency in past 15 minutes (+10)")
    else:
        freq_pts = 0

    # 2. Duplicate Group (max 20 pts)
    one_hour_ago = current_time - timedelta(minutes=60)
    dup_count = (
        db.query(Ticket)
        .filter(
            Ticket.agency_id == agency_id,
            Ticket.tboh == tboh,
            Ticket.created_at >= one_hour_ago,
        )
        .count()
    )
    if dup_count >= 2:
        dup_pts = 20
        reasons.append(f"DUPLICATE_REPEAT: {dup_count} prior tickets with same TBOH code '{tboh}' in past hour (+20)")
    elif dup_count == 1:
        dup_pts = 10
        reasons.append(f"DUPLICATE_FOUND: 1 prior ticket with same TBOH code '{tboh}' in past hour (+10)")
    else:
        dup_pts = 0

    # 3. Content Heuristics Group (max 25 pts)
    content_pts = 0
    matched_spam = [kw for kw in SPAM_KEYWORDS if kw in combined_text]
    if matched_spam:
        content_pts += 15
        reasons.append(f"SPAM_KEYWORDS: Detected suspicious phrases ({', '.join(matched_spam)}) (+15)")

    # Repeated punctuation or excessive shouting
    if re.search(r"[!?]{3,}", f"{title} {description}") or (len(title) > 10 and title.isupper()):
        content_pts += 10
        reasons.append("IRREGULAR_FORMATTING: Excessive capitalization or punctuation repeated (+10)")
    content_pts = min(25, content_pts)

    # 4. Behaviour / Velocity Group (max 20 pts)
    behaviour_pts = 0
    one_min_ago = current_time - timedelta(seconds=60)
    burst_count = (
        db.query(Ticket)
        .filter(
            Ticket.agency_id == agency_id,
            Ticket.created_at >= one_min_ago,
        )
        .count()
    )
    if burst_count >= 3:
        behaviour_pts = 20
        reasons.append(f"VELOCITY_BURST: {burst_count} submissions in under 60 seconds (+20)")
    elif source == "api":
        behaviour_pts = 5
    behaviour_pts = min(20, behaviour_pts)

    # 5. Account Verification Group (max 15 pts)
    agency = db.query(Agency).filter(Agency.id == agency_id).first()
    tier_lower = (agency.tier or "").lower() if agency else "standard"
    if "platinum" in tier_lower or "gold" in tier_lower:
        account_pts = 0
        is_verified_agency = True
    elif "standard" in tier_lower:
        account_pts = 5
        is_verified_agency = False
    else:
        account_pts = 15
        is_verified_agency = False

    raw_score = freq_pts + dup_pts + content_pts + behaviour_pts + account_pts

    # Crucial Rule: Authenticated verified agencies are capped at Yellow (69 max) unless a hard rule fired
    if is_verified_agency and raw_score >= 70:
        score = 69
        reasons.append("VERIFIED_AGENCY_CAP: Score capped at 69 (Yellow) due to verified agency status")
    else:
        score = min(100, max(0, raw_score))

    # Determine intake color
    if score >= 70:
        color = "red"
        reasons.append(f"INTAKE_RED: Score {score}/100 exceeds threshold 70; held for human review")
    elif score >= 31:
        color = "yellow"
        reasons.append(f"INTAKE_YELLOW: Score {score}/100 in review band (31-69); flagged for review")
    else:
        color = "green"
        reasons.append(f"INTAKE_GREEN: Score {score}/100 cleared directly for operational routing")

    breakdown = {
        "frequency": freq_pts,
        "duplicate": dup_pts,
        "content": content_pts,
        "behaviour": behaviour_pts,
        "account": account_pts,
        "total": score,
    }
    return score, color, reasons, breakdown


def process_auto_acknowledge(
    db: Session,
    ticket: Ticket,
    now: Optional[datetime] = None,
) -> Tuple[bool, Optional[str]]:
    """
    Phase 8D: Smart Auto-Acknowledge with Safety Guardrails.
    - Zero answers on sensitive topics (legal, chargeback, fraud).
    - Exactly ONE acknowledgement per duplicate group (OT24).
    - Never reply to automated senders (no-reply@, bounce@).
    - Checks reply budget.
    """
    current_time = now or get_current_time()

    # 1. Check if sender is an automated robot
    requester = db.query(User).filter(User.id == ticket.requester_id).first()
    requester_email = (requester.email or "").lower() if requester else ""
    for auto in AUTOMATED_SENDERS:
        if auto in requester_email:
            ticket.ack_sent = False
            ticket.ack_skipped_reason = "AUTOMATED_SENDER_IGNORED"
            db.commit()
            return False, "AUTOMATED_SENDER_IGNORED"

    # 2. Check for sensitive topics
    combined = f"{ticket.title} {ticket.description}".lower()
    for sensitive in SENSITIVE_TOPICS:
        if sensitive in combined:
            ticket.ack_sent = False
            ticket.ack_skipped_reason = "SENSITIVE_TOPIC_EXCLUDED"
            db.commit()
            return False, "SENSITIVE_TOPIC_EXCLUDED"

    # 3. Check duplicate group (OT24): Exactly one acknowledgement per duplicate group
    prior_ack = (
        db.query(Ticket)
        .filter(
            Ticket.agency_id == ticket.agency_id,
            Ticket.tboh == ticket.tboh,
            Ticket.ack_sent.is_(True),
            Ticket.id != ticket.id,
        )
        .first()
    )
    if prior_ack is not None:
        ticket.ack_sent = False
        ticket.ack_skipped_reason = f"DUPLICATE_GROUP_ALREADY_ACKNOWLEDGED (Reference: {prior_ack.ref})"
        db.commit()
        return False, ticket.ack_skipped_reason

    # 4. Check hourly reply budget for this agency (max 20/hr)
    one_hour_ago = current_time - timedelta(minutes=60)
    agency_acks_last_hour = (
        db.query(Ticket)
        .filter(
            Ticket.agency_id == ticket.agency_id,
            Ticket.ack_sent.is_(True),
            Ticket.created_at >= one_hour_ago,
        )
        .count()
    )
    if agency_acks_last_hour >= 20:
        ticket.ack_sent = False
        ticket.ack_skipped_reason = "HOURLY_REPLY_BUDGET_EXCEEDED"
        db.commit()
        return False, "HOURLY_REPLY_BUDGET_EXCEEDED"

    # All guardrails passed -> dispatch auto-acknowledgement
    ticket.ack_sent = True
    ticket.ack_skipped_reason = None

    db.add(
        TimelineEvent(
            ticket_id=ticket.id,
            type="ack.sent",
            summary=f"Automated acknowledgement sent with case reference '{ticket.ref}'. Priority: {ticket.priority}.",
            metadata_json={"ref": ticket.ref, "priority": ticket.priority, "tboh": ticket.tboh},
        )
    )
    db.add(
        AuditEvent(
            actor_id=None,
            action="ticket.auto_acknowledged",
            object_type="ticket",
            object_id=ticket.id,
            metadata_json={"ref": ticket.ref, "agency_id": ticket.agency_id},
        )
    )
    db.commit()
    return True, "ACKNOWLEDGED"
