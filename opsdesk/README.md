# OpsDesk: TBO Operations Ticketing Platform

> **VOYAGEHACK 4.0** — Zendesk Automation Topic  
> Designed & Built for TBO-shaped Operations

OpsDesk transforms isolated support tickets into **context-rich, travel-aware operational cases**. Linked by Agency and TBOH, routed by real-time operational context (region, availability, skills, load), escalated on purpose, and prioritized on the trip clock (Check-in and LCD proximity).

---

## 1. Quickstart (One-Command Startup)

### Prerequisites
- Python 3.10+
- Node.js 18+ & npm
- Git

### One-Command Launch

**On Windows (PowerShell):**
```powershell
./opsdesk/scripts/start.ps1
```
*(or via root npm script: `npm start`)*

**On Linux / macOS:**
```bash
chmod +x ./opsdesk/scripts/start.sh
./opsdesk/scripts/start.sh
```

- **Frontend Application:** [http://localhost:5173](http://localhost:5173)
- **Backend API:** [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **OpenAPI Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **OpenAPI ReDoc:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 2. Running Test Suites

Run both backend and frontend tests with a single command:

**On Windows (PowerShell):**
```powershell
./opsdesk/scripts/test.ps1
```
*(or via root npm script: `npm test`)*

**On Linux / macOS:**
```bash
chmod +x ./opsdesk/scripts/test.sh
./opsdesk/scripts/test.sh
```

---

## 3. Technology Stack & Architectural Decisions

| Layer | Technology | Rationale |
|---|---|---|
| **Backend** | Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2.0 | High performance, automatic OpenAPI contracts, strict type validation. |
| **Storage (Demo)** | SQLite with WAL mode (`PRAGMA journal_mode=WAL`) & foreign keys | Zero external database dependencies to install for local evaluation; production parity with PostgreSQL. |
| **Storage (Scale Plan)** | PostgreSQL + Read Replicas + Object Storage exports | Detailed in `opsdesk/docs/scaling.md`. |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons | Instant HMR, typed UI contracts, accessible design tokens. |
| **Testing** | Pytest + HTTPX (backend), Vitest + React Testing Library (frontend) | Comprehensive unit, API, and UI component coverage. |

---

## 4. Phase-by-Phase Roadmap

- [x] **Phase 0: Setup, Contracts & Decisions** (Current)
  - Running skeleton & OpenAPI schema
  - Database connection pool & SQLite WAL mode
  - Design tokens, accessible status badges, loading/empty/error states
  - Standardized error envelope with `correlation_id`
  - Automated start and test scripts (`start.ps1`, `start.sh`, `test.ps1`)
  - CI pipeline with secret scanning
- [ ] **Phase 1: Foundation (Data, Auth, Roles & Shell)**
- [ ] **Phase 2: MVP-1 Context-Rich Tickets & Timeline**
- [ ] **Phase 3: MVP-2 Routing & Ownership (5 Queue Views)**
- [ ] **Phase 4: MVP-3 Side Conversations & Outbox**
- [ ] **Phase 5: MVP-4 Travel-Aware SLA & Escalation Manager**
- [ ] **Phase 6: MVP-5 Insights & MVP-6 Data Access / Export**
- [ ] **Phase 7: MVP-7 Roles Hardening & Quality**
- [ ] **Phase 8: Innovation Layer (Smart Intake, Trip-Clock, Case Memory, Replay)**
- [ ] **Phase 9: Integration, Proof & Release**

---

## 5. Domain Assumptions & Configuration

All system defaults (regexes, intent taxonomy, SLA tables, routing weights) are documented in:
- `opsdesk/docs/assumptions.md`
- `opsdesk/docs/design_tokens.md`
- `opsdesk/seed/seed_config.yaml`
