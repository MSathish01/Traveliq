import hashlib
import json
import os
import secrets
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import bcrypt
from fastapi import FastAPI, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, text

WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
DATABASE_URL = os.environ.get(
    "OPSDESK_DATABASE_URL",
    f"sqlite:///{(WORKSPACE_ROOT / 'opsdesk.db').as_posix()}",
)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)

app = FastAPI(title="OpsDesk API", version="0.1.0")


class LoginRequest(BaseModel):
    email: str
    password: str


def _timestamp(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S.%f")


def _public_user(row: Any) -> dict[str, Any]:
    regions = row["regions"]
    if isinstance(regions, str):
        regions = json.loads(regions)
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "role": row["role"],
        "agency_id": row["agency_id"],
        "regions": regions,
        "active": bool(row["active"]),
    }


def _error(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "correlation_id": str(uuid4()),
                "details": [],
            }
        },
    )


@app.middleware("http")
async def add_request_headers(request, call_next):
    started_at = time.perf_counter()
    correlation_id = request.headers.get("X-Correlation-ID") or str(uuid4())
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    response.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - started_at) * 1000:.2f}"
    return response


@app.get("/health")
def health() -> dict[str, str]:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "app": "OpsDesk",
        "version": app.version,
        "database": "sqlite" if DATABASE_URL.startswith("sqlite") else "connected",
    }


@app.post("/api/v1/auth/login")
def login(payload: LoginRequest):
    password = payload.password.encode("utf-8")
    if len(password) > 72:
        return _error(401, "UNAUTHORIZED", "Email or password is incorrect.")

    with engine.begin() as connection:
        user = connection.execute(
            text(
                "SELECT id, name, email, password_hash, role, agency_id, regions, active "
                "FROM users WHERE lower(email) = lower(:email) AND active = 1"
            ),
            {"email": payload.email.strip()},
        ).mappings().first()

        if user is None or not bcrypt.checkpw(password, user["password_hash"].encode("utf-8")):
            return _error(401, "UNAUTHORIZED", "Email or password is incorrect.")

        access_token = secrets.token_urlsafe(32)
        now = datetime.utcnow()
        connection.execute(
            text(
                "INSERT INTO user_sessions "
                "(id, user_id, token_hash, created_at, expires_at, revoked_at) "
                "VALUES (:id, :user_id, :token_hash, :created_at, :expires_at, NULL)"
            ),
            {
                "id": str(uuid4()),
                "user_id": user["id"],
                "token_hash": hashlib.sha256(access_token.encode("utf-8")).hexdigest(),
                "created_at": _timestamp(now),
                "expires_at": _timestamp(now + timedelta(hours=12)),
            },
        )

        return {"access_token": access_token, "token_type": "bearer", "user": _public_user(user)}


def _authenticated_user(authorization: str | None):
    if not authorization or not authorization.startswith("Bearer "):
        return None

    token = authorization[7:].strip()
    if not token:
        return None

    now = _timestamp(datetime.utcnow())
    with engine.connect() as connection:
        return connection.execute(
            text(
                "SELECT u.id, u.name, u.email, u.role, u.agency_id, u.regions, u.active "
                "FROM user_sessions s JOIN users u ON u.id = s.user_id "
                "WHERE s.token_hash = :token_hash AND s.revoked_at IS NULL "
                "AND s.expires_at > :now AND u.active = 1"
            ),
            {
                "token_hash": hashlib.sha256(token.encode("utf-8")).hexdigest(),
                "now": now,
            },
        ).mappings().first()


@app.get("/api/v1/auth/me")
def current_user(authorization: str | None = Header(default=None)):
    user = _authenticated_user(authorization)
    if user is None:
        return _error(401, "UNAUTHORIZED", "A valid bearer token is required.")
    return _public_user(user)


@app.post("/api/v1/auth/logout")
def logout(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        return _error(401, "UNAUTHORIZED", "A valid bearer token is required.")

    token = authorization[7:].strip()
    if not token:
        return _error(401, "UNAUTHORIZED", "A valid bearer token is required.")

    with engine.begin() as connection:
        result = connection.execute(
            text(
                "UPDATE user_sessions SET revoked_at = :revoked_at "
                "WHERE token_hash = :token_hash AND revoked_at IS NULL"
            ),
            {
                "token_hash": hashlib.sha256(token.encode("utf-8")).hexdigest(),
                "revoked_at": _timestamp(datetime.utcnow()),
            },
        )
    if result.rowcount == 0:
        return _error(401, "UNAUTHORIZED", "A valid bearer token is required.")
    return {"status": "signed_out"}
