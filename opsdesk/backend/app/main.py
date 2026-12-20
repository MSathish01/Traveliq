import asyncio
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from sqlalchemy.orm import Session

from opsdesk.backend.app.core.config import settings
from opsdesk.backend.app.core.logging import logger
from opsdesk.backend.app.core.database import engine, Base, get_db, ensure_sqlite_schema
from opsdesk.backend.app.core.errors import (
    AppError,
    app_error_handler,
    validation_error_handler,
    generic_error_handler,
)
from opsdesk.backend.app.core import models  # noqa: F401
from opsdesk.backend.app.auth_access.router import auth_router, users_router
from opsdesk.backend.app.tickets.router import router as tickets_router
from opsdesk.backend.app.routing.router import router as routing_router, queues_router
from opsdesk.backend.app.conversations.router import router as conversations_router
from opsdesk.backend.app.sla.router import router as sla_router
from opsdesk.backend.app.insights.router import router as insights_router
from opsdesk.backend.app.data_access.router import router as data_router
from opsdesk.backend.app.intent.router import intent_router
from opsdesk.backend.app.audit.router import router as audit_router
from opsdesk.backend.app.admin_config.router import router as admin_config_router
from opsdesk.backend.app.dashboard.router import router as dashboard_router
from opsdesk.backend.app.intake.router import router as intake_router
from opsdesk.backend.app.archival.router import router as archival_router
from opsdesk.backend.app.sla.scheduler import sla_scheduler_loop
from opsdesk.backend.app.core.seed import seed_demo_data
from opsdesk.backend.app.auth_access.dependencies import get_current_user
from opsdesk.backend.app.core.models import User


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing OpsDesk backend...")
    # Create tables if not present (managed by Alembic in migration flows)
    Base.metadata.create_all(bind=engine)
    if "sqlite" in settings.DATABASE_URL:
        ensure_sqlite_schema()
    logger.info("Database initialized with WAL mode.")
    scheduler_task = asyncio.create_task(sla_scheduler_loop(60))
    yield
    scheduler_task.cancel()
    try:
        await scheduler_task
    except asyncio.CancelledError:
        pass
    logger.info("Shutting down OpsDesk backend.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="OpsDesk: Travel-aware Operations Ticketing Platform (VOYAGEHACK 4.0)",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.include_router(auth_router, prefix=settings.API_V1_STR, tags=["Authentication"])
app.include_router(users_router, prefix=settings.API_V1_STR, tags=["Users"])
app.include_router(tickets_router, prefix=settings.API_V1_STR, tags=["Tickets"])
app.include_router(routing_router, prefix=settings.API_V1_STR, tags=["Routing"])
app.include_router(queues_router, prefix=settings.API_V1_STR, tags=["Queues"])
app.include_router(conversations_router, prefix=settings.API_V1_STR, tags=["Conversations"])
app.include_router(sla_router, prefix=settings.API_V1_STR, tags=["SLA"])
app.include_router(insights_router, prefix=settings.API_V1_STR, tags=["Insights"])
app.include_router(data_router, prefix=settings.API_V1_STR, tags=["Data Access"])
app.include_router(intent_router, prefix=settings.API_V1_STR, tags=["Intent Classification"])
app.include_router(audit_router, prefix=settings.API_V1_STR, tags=["Audit Log"])
app.include_router(admin_config_router, prefix=settings.API_V1_STR, tags=["Configuration"])
app.include_router(dashboard_router, prefix=settings.API_V1_STR, tags=["Dashboard"])
app.include_router(intake_router, prefix=settings.API_V1_STR, tags=["Smart Intake Gate"])
app.include_router(archival_router, prefix=settings.API_V1_STR, tags=["Archival"])

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Correlation ID and Request Timing Middleware
@app.middleware("http")
async def add_correlation_and_timing(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    request.state.correlation_id = correlation_id
    
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    
    response.headers["X-Correlation-ID"] = correlation_id
    response.headers["X-Process-Time-Ms"] = f"{process_time:.2f}"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# Register Exception Handlers
app.add_exception_handler(AppError, app_error_handler)
app.add_exception_handler(RequestValidationError, validation_error_handler)
app.add_exception_handler(Exception, generic_error_handler)


# Health Check Endpoints
@app.get("/health", tags=["System"])
@app.get(f"{settings.API_V1_STR}/health", tags=["System"])
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "database": "sqlite_wal" if "sqlite" in settings.DATABASE_URL else "postgresql",
    }


@app.get(f"{settings.API_V1_STR}/config/taxonomy", tags=["System"])
def get_system_taxonomy():
    """Returns the current system intent, theme, and priority taxonomy."""
    return {
        "intents": settings.INTENTS,
        "themes": settings.THEMES,
        "priorities": settings.PRIORITIES,
        "statuses": settings.STATUSES,
        "roles": settings.ROLES,
        "tboh_pattern": settings.TBOH_REGEX,
    }


@app.post(f"{settings.API_V1_STR}/seed/demo", tags=["System"])
def seed_demo(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "admin":
        raise AppError("FORBIDDEN", "Only admins can seed demo data", status_code=403)
    return seed_demo_data(db)
