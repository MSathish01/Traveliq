from datetime import datetime, timezone
from typing import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from opsdesk.backend.app.auth_access.security import hash_session_token
from opsdesk.backend.app.core.database import get_db
from opsdesk.backend.app.core.errors import ForbiddenError, UnauthorizedError
from opsdesk.backend.app.core.models import User, UserSession

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError()

    session = (
        db.query(UserSession)
        .filter(
            UserSession.token_hash == hash_session_token(credentials.credentials),
            UserSession.revoked_at.is_(None),
        )
        .first()
    )
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if session is None or session.expires_at <= now:
        raise UnauthorizedError("Session is invalid or expired")

    user = db.query(User).filter(User.id == session.user_id, User.active.is_(True)).first()
    if user is None:
        raise UnauthorizedError("User is inactive or no longer exists")
    return user


def require_roles(*roles: str) -> Callable:
    def role_dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise ForbiddenError("This role cannot access the requested resource")
        return user

    return role_dependency
