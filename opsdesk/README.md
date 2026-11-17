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

- [x] **Phase 0: Setup, Contracts & Decisions**
  - Running skeleton & OpenAPI schema
  - Database connection pool & SQLite WAL mode
  - Design tokens, accessible status badges, loading/empty/error states
  - Standardized error envelope with `correlation_id`
  - Automated start and test scripts (`start.ps1`, `start.sh`, `test.ps1`)
  - CI pipeline with secret scanning
- [x] **Phase 1: Foundation (Data, Auth, Roles & Shell)**
  - Seed v1 data with 5 roles and agencies across 4 global regions
  - Token-based bearer authentication with secure session tracking
  - Object-level security isolating requesters strictly to their agency tickets (OT19)
  - Full audit logging on user actions and authentication events
- [x] **Phase 2: MVP-1 Context-Rich Tickets & Timeline**
  - Mandatory travel context fields: TBOH (`TBOH-\d{6}`), Check-in date, LCD date, Priority, Region (OT01)
  - Strict status flow engine: `new` -> `open` -> `pending` -> `escalated` -> `resolved` -> `closed` (OT02)
  - Full audit-driven Activity Timeline recording lifecycle, status, and linking events (OT02)
  - Auto-linking engine: Rule L1 (same TBOH) and Rule L2 (same agency & intent within 30 days) (OT03)
  - Suggested links panel: Rule L3 (same agency within 7 days) and manual link/unlink with timeline logging (OT04)
  - 10-Intent taxonomy engine with weighted keyword heuristics, confidence scoring, uncertainty fallback, and manual override (OT05)
  - Requester "My Tickets" view with real-time status and timeline tracking (OT19 MVP)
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

---

## 6. MVP-1 Context-Rich Tickets Specification (Phase 2)

### 6.1 Intent Taxonomy & Auto-Suggest (OT05)
The system categorizes all operational tickets into a 10-intent taxonomy:
1. `refund`: Flight/hotel booking cancellations, credit notes, refunds.
2. `cancellation`: Booking void, itinerary cancellation, termination.
3. `amendment`: Date changes, passenger name updates, itinerary modifications.
4. `voucher_confirmation`: Missing vouchers, delayed booking confirmation emails.
5. `payment_issue`: Failed transactions, double charges, gateway errors.
6. `inventory_sync`: Room rate mismatch, oversold inventory, supplier availability.
7. `supplier_issue`: Supplier delays, non-responsive hotel/airline partners.
8. `check_in_issue`: Guests denied check-in, reception emergencies, stranded travelers.
9. `special_request`: Late arrivals, dietary requirements, room accessibility.
10. `other`: Fallback for unclassified inquiries.

**Suggestion Heuristic:**
- Weighted keyword matching (Title = 2.5x weight, Description = 1.0x weight).
- Emergency check-in heuristics boost high-priority triage.
- Confidence scoring: $Confidence = \frac{Score_{best}}{\sum Score}$. Scores below $0.50$ are flagged as uncertain (`is_uncertain = true`) with fallback to `other` and an optional candidate suggestion for human review.
- Requester or agent can override the suggestion directly via the dropdown.

### 6.2 Strict State Machine Transitions (OT02)
Ticket status flow strictly enforces the operational progression:
- `new` $\rightarrow$ `open`
- `open` $\rightarrow$ `pending`, `escalated`
- `pending` $\rightarrow$ `open`, `escalated`, `resolved`
- `escalated` $\rightarrow$ `pending`, `resolved`
- `resolved` $\rightarrow$ `open`, `closed`
- `closed` $\rightarrow$ Terminal state (no further transitions permitted)

Invalid status jumps return HTTP `409 Conflict` with an actionable rejection message.

### 6.3 Linking Rules (OT03 & OT04)
- **Rule L1 (Same TBOH):** When a ticket is created with the same TBOH booking code as an existing ticket, it is automatically linked with `strength = strong`.
- **Rule L2 (Same Agency & Intent $\le$ 30 days):** Automatically linked with `strength = medium`.
- **Rule L3 (Same Agency $\le$ 7 days):** Surfaced as suggested links with `strength = weak`. One-click manual linking is provided in the ticket UI.
- **Manual Link / Unlink:** Agents can manually link or unlink related tickets with audit events recorded directly to the activity timeline.
