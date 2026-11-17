import hashlib
import secrets
import time
from typing import Dict, List, Tuple

import bcrypt

# Rate limiter state: key -> list of failure timestamps
_failed_attempts: Dict[str, List[float]] = {}
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_WINDOW_SECONDS = 300  # 5 minutes


def hash_password(password: str) -> str:
    encoded = password.encode("utf-8")
    if len(encoded) > 72:
        raise ValueError("Password must be at most 72 UTF-8 bytes")
    return bcrypt.hashpw(encoded, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    encoded = password.encode("utf-8")
    if len(encoded) > 72:
        return False
    try:
        return bcrypt.checkpw(encoded, password_hash.encode("ascii"))
    except (ValueError, TypeError):
        return False


def create_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def check_login_rate_limit(key: str) -> Tuple[bool, int]:
    """
    Checks if a given key (email or IP) is currently locked out from login.
    Returns (allowed: bool, retry_after_seconds: int).
    """
    now = time.time()
    attempts = _failed_attempts.get(key, [])
    # Prune attempts older than the window
    recent = [t for t in attempts if now - t < LOCKOUT_WINDOW_SECONDS]
    _failed_attempts[key] = recent

    if len(recent) >= MAX_FAILED_ATTEMPTS:
        oldest_relevant = recent[0]
        retry_after = int(LOCKOUT_WINDOW_SECONDS - (now - oldest_relevant)) + 1
        return False, max(1, retry_after)
    return True, 0


def record_login_failure(key: str) -> None:
    """Records a failed login attempt for the key."""
    now = time.time()
    attempts = _failed_attempts.get(key, [])
    recent = [t for t in attempts if now - t < LOCKOUT_WINDOW_SECONDS]
    recent.append(now)
    _failed_attempts[key] = recent


def record_login_success(key: str) -> None:
    """Clears failed login attempts upon successful authentication."""
    if key in _failed_attempts:
        del _failed_attempts[key]


def reset_rate_limits() -> None:
    """Reset rate limiter state (used in tests)."""
    _failed_attempts.clear()
