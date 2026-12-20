# OpsDesk System Architecture

## 1. High-Level Layers

1. **Presentation Layer (`opsdesk/frontend/src/`)**:
   - React 18 + TypeScript + Tailwind CSS SPA wrapped in `ErrorBoundary`.
   - Views: `LeadDashboardView`, `QueuesView`, `TicketList`, `TicketDetailView`, `CaseMemoryCard`, `NextDeadlineCard`, `SideConversationsCard`, `IntakeReviewView`, `InsightsView`, `ReportsView`, `ArchiveView`, `ConfigView`, `UsersAdminView`, `AuditView`.
   - Real-time layer: `useTicketChanges` + `usePolling` polling `/api/v1/tickets/changes?updated_since=...` every 4 seconds (pauses when tab is hidden).

2. **API & Middleware Layer (`opsdesk/backend/app/main.py`)**:
   - FastAPI routers for `auth_access`, `tickets`, `routing`, `queues`, `conversations`, `sla`, `insights`, `data_access`, `intent`, `audit`, `admin_config`, `dashboard`, `intake`, and `archival`.
   - Middleware adds `X-Correlation-ID`, `X-Process-Time-Ms`, and security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
   - Lifespan runs `sla_scheduler_loop(60)` every minute to recalculate SLA states for open tickets.

3. **Domain Services & Deterministic Intelligence**:
   - **Linkage (`linkage/`)**: Rule L1 (TBOH match) + Rule L2 (requester + time window).
   - **Intent (`intent/`)**: Deterministic keyword/phrase scoring; confidence `< 0.50` falls back to `"other"`.
   - **Routing (`routing/`)**: Configurable weights (`region 40`, `availability 25`, `capacity 20`, `intent_skill 15`), deterministic tie-breaking, `/api/v1/routing/workload` DB aggregation.
   - **SLA (`sla/`)**: Multipliers based on earliest upcoming `check_in_at` or `lcd_at` (`>7d x1`, `<=7d x0.75`, `<=72h x0.5`, `<=24h x0.25`), `at_risk` at 75%, `breached` at 100%, simulation clock, Save Window detection.
   - **Smart Intake Gate (`intake/`)**: Repetition capped at Yellow (40 pts), flood recovery buffer, never deletes submissions.
   - **Data Access & Archival (`data_access/`, `archival/`)**: Keyset cursor CSV streaming export (`O(1)` memory) and >90-day archival with TBOH search.

4. **Persistence (`opsdesk/backend/app/core/database.py` & `models.py`)**:
   - SQLAlchemy ORM with SQLite WAL mode for local/demo and PostgreSQL compatibility via `DATABASE_URL` + Alembic migrations.
