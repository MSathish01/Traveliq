from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.dependencies import (
    bearer_scheme,
    get_current_user,
    require_roles,
)
from opsdesk.backend.app.auth_access.schemas import LoginRequest, LoginResponse, UserRead
from opsdesk.backend.app.auth_access.security import (
    create_session_token,
    hash_session_token,
    verify_password,
)
from opsdesk.backend.app.core.config import settings
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import UnauthorizedError
from opsdesk.backend.app.core.models import AuditEvent, User, UserSession, utcnow
from fastapi.security import HTTPAuthorizationCredentials

auth_router = APIRouter(prefix="/auth")
users_router = APIRouter()


@auth_router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if user is None or not user.active or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedError("Email or password is incorrect")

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
            metadata_json={},
        )
    )
    db.commit()
    return LoginResponse(access_token=token, expires_at=expires_at, user=user)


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
