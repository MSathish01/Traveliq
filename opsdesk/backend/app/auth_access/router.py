from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from fastapi.security import HTTPAuthorizationCredentials

from opsdesk.backend.app.auth_access.dependencies import (
    bearer_scheme,
    get_current_user,
    require_roles,
)
from opsdesk.backend.app.auth_access.schemas import LoginRequest, LoginResponse, UserRead
from opsdesk.backend.app.auth_access.security import (
    check_login_rate_limit,
    create_session_token,
    hash_session_token,
    record_login_failure,
    record_login_success,
    verify_password,
)
from opsdesk.backend.app.core.config import settings
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError, NotFoundError, UnauthorizedError
from opsdesk.backend.app.core.models import Agency, AuditEvent, User, UserSession, utcnow

auth_router = APIRouter(prefix="/auth")
users_router = APIRouter()


class UserAdminUpdate(BaseModel):
    role: Optional[str] = None
    availability: Optional[str] = Field(None, pattern=r"^(online|away|offline)$")
    capacity: Optional[int] = Field(None, ge=1, le=50)
    skills: Optional[List[str]] = None
    regions: Optional[List[str]] = None
    active: Optional[bool] = None


@auth_router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    email_key = payload.email.lower().strip()

    # Rate limiting: max 5 failed attempts within 5 minutes (OT21)
    allowed, retry_after = check_login_rate_limit(email_key)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed login attempts. Please try again in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.query(User).filter(User.email == email_key).first()
    if user is None or not user.active or not verify_password(payload.password, user.password_hash):
        record_login_failure(email_key)
        db.add(
            AuditEvent(
                actor_id=user.id if user else None,
                action="auth.login_failed",
                object_type="user",
                metadata_json={"email": email_key},
            )
        )
        db.commit()
        raise UnauthorizedError("Email or password is incorrect")

    record_login_success(email_key)

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    expires_at = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_session_token()
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_session_token(token),
            expires_at=expires_at,
        )
    )
    db.add(
        AuditEvent(
            actor_id=user.id,
            action="auth.login",
            object_type="user_session",
            metadata_json={"email": email_key},
        )
    )
    db.commit()
    return LoginResponse(access_token=token, expires_at=expires_at, user=user)


@auth_router.get("/demo-accounts")
def list_demo_accounts(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Returns seeded synthetic demo accounts grouped by role for the demo switcher (OT20/Section 6).
    Requires authentication.
    """
    users = db.query(User).filter(User.active.is_(True)).all()
    grouped: Dict[str, List[dict]] = {
        "requesters": [],
        "agents": [],
        "escalation_managers": [],
        "leads": [],
        "admins": [],
    }

    agencies = {a.id: a.name for a in db.query(Agency).all()}

    for u in users:
        item = {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role,
            "agency_name": agencies.get(u.agency_id) if u.agency_id else None,
            "regions": u.regions,
            "availability": u.availability,
        }
        if u.role == "requester":
            grouped["requesters"].append(item)
        elif u.role == "agent":
            grouped["agents"].append(item)
        elif u.role == "escalation_manager":
            grouped["escalation_managers"].append(item)
        elif u.role == "lead":
            grouped["leads"].append(item)
        elif u.role == "admin":
            grouped["admins"].append(item)

    return {
        "note": "Demo passwords are set via OPSDESK_DEMO_PASSWORD environment variable.",
        "accounts": grouped,
    }


@auth_router.post("/logout", status_code=204)
def logout(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> None:
    session = (
        db.query(UserSession)
        .filter(
            UserSession.user_id == user.id,
            UserSession.token_hash == hash_session_token(credentials.credentials),
            UserSession.revoked_at.is_(None),
        )
        .first()
    )
    if session is not None:
        session.revoked_at = utcnow()
        db.add(
            AuditEvent(
                actor_id=user.id,
                action="auth.logout",
                object_type="user_session",
                object_id=session.id,
                metadata_json={},
            )
        )
        db.commit()


@auth_router.get("/me", response_model=UserRead)
def get_me(user: User = Depends(get_current_user)) -> User:
    return user


@users_router.get("/users", response_model=list[UserRead])
def list_users(
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("agent", "escalation_manager", "lead", "admin")),
) -> list[User]:
    return db.query(User).filter(User.active.is_(True)).order_by(User.name).all()


@users_router.get("/admin/users")
def admin_list_users(
    role: Optional[str] = None,
    agency_id: Optional[str] = None,
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("lead", "admin")),
) -> List[Dict[str, Any]]:
    """Lists all users with full metadata for the Admin Users management view."""
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    if agency_id:
        query = query.filter(User.agency_id == agency_id)

    agencies = {a.id: a.name for a in db.query(Agency).all()}
    users = query.order_by(User.role.asc(), User.name.asc()).all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role,
            "agency_id": u.agency_id,
            "agency_name": agencies.get(u.agency_id) if u.agency_id else None,
            "regions": u.regions,
            "skills": u.skills,
            "availability": u.availability,
            "capacity": u.capacity,
            "shift_start": u.shift_start,
            "shift_end": u.shift_end,
            "active": u.active,
            "created_at": u.created_at,
        }
        for u in users
    ]


@users_router.patch("/admin/users/{user_id}")
def admin_update_user(
    user_id: str,
    payload: UserAdminUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles("admin")),
):
    """Admin-only: updates user settings, roles, regions, and active status."""
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise NotFoundError("User not found.")

    if payload.role is not None:
        if payload.role not in settings.ROLES:
            raise HTTPException(status_code=400, detail=f"Invalid role '{payload.role}'. Must be one of {settings.ROLES}")
        target_user.role = payload.role
    if payload.availability is not None:
        target_user.availability = payload.availability
    if payload.capacity is not None:
        target_user.capacity = payload.capacity
    if payload.skills is not None:
        target_user.skills = payload.skills
    if payload.regions is not None:
        target_user.regions = payload.regions
    if payload.active is not None:
        target_user.active = payload.active

    db.add(
        AuditEvent(
            actor_id=actor.id,
            action="admin.user_updated",
            object_type="user",
            object_id=target_user.id,
            metadata_json={"updated_fields": list(payload.model_dump(exclude_unset=True).keys())},
        )
    )
    db.commit()
    db.refresh(target_user)
    return {"status": "updated", "id": target_user.id, "name": target_user.name, "role": target_user.role}
