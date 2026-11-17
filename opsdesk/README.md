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
- [x] **Phase 3: MVP-2 Routing & Ownership (5 Queue Views)**
  - 4-dimension deterministic routing scorer (region, availability, capacity, skills) (OT06)
  - Full assignment lifecycle: assign, reassign, unassign with timeline audit logging (OT07)
  - 5 Operational Queue Views: Triage, My Queue, By Region, By Intent, Linked Cases (OT08)
  - Priority-first queue sorting (`urgent` > `high` > `normal` > `low`, then `created_at` ASC)
- [x] **Phase 4: MVP-3 Side Conversations & Outbox**
  - Explicit recipient list per thread (external, internal, role-bound `ticket_owner`) (OT09)
  - Transfer review: re-checks recipients upon handover, updates role-bound, preserves external, flags previous owner (OT10)
  - Internal notes vs external replies with visible labels; internal notes never reach outbox or requesters (OT11)
  - Outbox delivery simulation (`queued`, `sent`, `delivered`, `failed`) with retry limit
- [x] **Phase 5: MVP-4 Travel-Aware SLA & Escalation Manager**
- [x] **Phase 6: MVP-5 Insights & MVP-6 Data Access / Export**
- [x] **Phase 7: MVP-7 Roles Hardening & Quality**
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

---

## 7. MVP-2 Routing Engine & Queues (Phase 3)

### 7.1 Multi-Dimensional Routing Scorer (OT06)
Tickets are matched deterministically to the best available agent based on a 4-dimension scoring model:
1. **Region Match (Weight: 0.35, Hard Filter):** Agent must have operational coverage in the ticket's region (`APAC`, `EMEA`, `Americas`, `LATAM`).
2. **Current Availability & Shift (Weight: 0.25):** Online agents with active shift windows receive full score; offline agents or agents outside shift hours receive 0.
3. **Available Capacity (Weight: 0.25):** Scored as `(1 - active_tickets / max_capacity)`. Agents at full capacity are disqualified.
4. **Skill Matching (Weight: 0.15):** Match score between agent skills (`refund_specialist`, `vip_handling`, `ticketing_escalations`, `hotel_operations`) and the ticket's classified intent.

**Deterministic Tie-Breaking:**
When scores tie, ties are broken deterministically by:
1. Lowest current active ticket load (`current_load ASC`)
2. Deterministic UUID ordering (`agent.id ASC`)

**Transparent Routing Reasons:**
Every routing decision generates a human-readable explanation recorded directly in `ticket.routing_reason` (e.g., *"Matched agent Priya Sharma (score: 0.92) with region: APAC, availability: online, capacity: 2/5, skill: refund_specialist"*). If no eligible agent is available, the reason explicitly notes why (*"No available agent in region APAC with capacity"*).

### 7.2 Ownership & Reassignment (OT07)
- **Assign / Reassign:** Agents and admins can assign or reassign tickets to any qualified team member.
- **Unassign:** Tickets can be unassigned back to the queue (`owner = null`) with state captured.
- **Timeline Audit:** Every assignment, reassignment, and unassignment action emits a permanent `ASSIGNMENT_CHANGED` timeline entry with previous and new owners.

### 7.3 Operational Queue Views (OT08)
Five purpose-built operational queue feeds:
1. **Triage:** Unassigned tickets awaiting review or auto-routing.
2. **My Queue:** Tickets currently owned by the authenticated agent.
3. **By Region:** Filterable operational queues grouped by global travel markets (`APAC`, `EMEA`, `Americas`, `LATAM`).
4. **By Intent:** Operational queues segregated by travel operational category (cancellations, vouchers, payments, check-in emergencies).
5. **Linked Cases:** Tickets that belong to clusters of multi-ticket cases (shared TBOH or agency history).

**Deterministic Priority Sorting:**
All queues are strictly ordered by operational urgency:
1. Priority Rank: `urgent` (4) > `high` (3) > `normal` (2) > `low` (1)
2. In-band Age: `created_at ASC` (oldest open tickets first)

---

## 8. MVP-3 Side Conversations, Recipient Transfer & Outbox (Phase 4)

### 8.1 Explicit Thread Recipients (OT09)
Side conversations decouple internal discussions and third-party supplier inquiries from the primary ticket channel:
- **Thread-Scoped Recipient Lists:** Recipients belong to specific conversation threads, preventing inadvertent broadcast to general ticket followers.
- **Three Recipient Kinds:**
  1. `external_email`: Validated third-party email addresses (hotel suppliers, airline partners, GDS desks).
  2. `internal_user`: Named internal colleagues or specialists.
  3. `role_ref`: Role-bound references (e.g. `ticket_owner`, `escalation_manager`).
- **Validation**: Strict RFC email validation for `external_email`. External replies require at least one active recipient before dispatch.

### 8.2 Safe Ticket Transfer & Recipient Review (OT10)
Transferring a ticket (`POST /api/v1/tickets/{id}/transfer`) automatically audits all active side conversation threads:
- **External Emails:** Preserved **unchanged** (`reservations@airline.com` is never replaced or stripped).
- **Internal Users:** Preserved **unchanged**, with previous owners explicitly flagged (`flagged as previous owner`).
- **Role-Bound Recipients (`ticket_owner`):** Automatically re-resolved to the **new ticket owner**.
- **Audit & Review Persistence:** Generates a structured `TransferReview` snapshot recording before and after recipient states and writes a `ticket.transferred` timeline event.

### 8.3 Internal Notes vs. External Replies (OT11)
- **Internal Notes:**
  - Clearly styled with an amber lock badge.
  - Visible only to internal agents and managers.
  - **Zero outbox footprint**: Guaranteed never to generate outbox records or reach external suppliers or requesters.
- **External Replies:**
  - Styled with a blue dispatch badge.
  - Generates an `OutboxMessage` record for each active recipient.

### 8.4 Simulated Outbox Delivery & Retry
- **Delivery States:** `queued` $\rightarrow$ `sent` $\rightarrow$ `delivered` (or `failed`).
- **Failure Simulation & Resilience:** Network or MTA rejections simulate `failed` state with detailed error logs.
- **Retry Mechanism:** Failed dispatches can be retried on-demand (`POST /api/v1/conversations/outbox/{id}/retry`), incrementing attempt counts up to a maximum threshold of 3 attempts.

---

## 9. MVP-4 Travel-Aware SLA & Escalation Manager (Phase 5)

### 9.1 Multiplier & Holiday Aware SLA Engine (OT12)
- **Base Resolution Windows:** Urgent (4h), High (8h), Normal (24h), Low (48h).
- **Agency Tier Multiplier:** Platinum (0.50x), Gold (0.75x), Standard (1.00x).
- **Check-In Proximity Multiplier:** Tickets within 24 hours of guest check-in receive an emergency 0.50x acceleration multiplier.
- **Regional Holiday Awareness:** 2026 regional holiday calendar pauses SLA calculation during observed market holidays.

### 9.2 Simulation Clock & SLA Transitions (OT13)
- **Simulated Clock Widget:** Allows test evaluators to advance simulated time (`+1h`, `+6h`, `+24h`) without waiting.
- **Dynamic SLA States:**
  - `on_track`: < 75% elapsed window.
  - `at_risk`: $\ge$ 75% and < 100% elapsed window.
  - `breached`: $\ge$ 100% elapsed window.

### 9.3 Escalation Workflow & Manager Handover (OT14)
- **Escalate Ticket Dialog:** Select escalation reason (`approaching_sla_breach`, `complex_supplier_dispute`, `vip_agency_request`), target tier (`T2_SUPPORT`, `LEAD_OPS`, `SUPPLIER_LIAISON`), and handover notes.
- **Manager Resolution:** Escalation managers can reassign or return the ticket to the originating agent with structured return notes.

---

## 10. MVP-5 Insights, Auto-Tagging & MVP-6 Keyset Streaming CSV Export (Phase 6)

### 10.1 Automated Theme Extraction & Tagging (OT16)
- **Dynamic Classification:** Automatically categorizes tickets across 6 operational operational themes: `refund_delay`, `hotel_no_show`, `flight_schedule_change`, `payment_gateway_failure`, `room_type_mismatch`, `visa_document_delay`.
- **Confidence Scoring:** High-confidence rules assign primary operational themes while maintaining explainability.

### 10.2 Keyset Streaming CSV Export (OT17)
- **O(1) Memory Footprint:** Streams up to 50,000+ tickets in chunks of 500 rows using keyset pagination (`id > last_id`).
- **Zero Buffer Overhead:** Tested benchmark achieved 1,712 rows/sec with only 5.36 MB memory consumption.
- **Deterministic Row Counts:** CSV export count strictly matches the exact database count for the active filter set.

### 10.3 Archival Engine (OT17/OT18)
- **Nightly Retention Threshold:** Closed tickets older than 90 days (configurable) are indexed and transitioned to archival tables.
- **Full Searchability:** Historical cases remain searchable by TBOH booking code or agency ID without impacting active queue performance.

---

## 11. MVP-7 Roles Hardening & System Operations (Phase 7)

### 11.1 Least Privilege Role Matrix & Agency Isolation (OT19 / OT20)
- **Agency Isolation (OT19):** Requesters are strictly confined to their own agency's tickets. Cross-agency ticket lookups, searches, exports, and manual links return `403 Forbidden`.
- **Role Privileges (OT20):**
  - `requester`: Can create tickets, view own agency tickets, post messages, view status. Forbidden from changing status, assigning tickets, escalating, accessing operational queues, or viewing audit logs.
  - `agent`: Can update status, manage assignments, participate in side conversations, view queues, and initiate escalations. Forbidden from modifying system configuration or viewing audit logs.
  - `escalation_manager`: Special privileges for handling escalated queues, managing return handovers, and resolving tier-2 disputes.
  - `lead`: Access to the complete Lead Dashboard (`/api/v1/dashboard/summary`), audit inspection log, and system configuration tuning.
  - `admin`: Full administrative control, including user metadata and capacity management (`PATCH /api/v1/admin/users/{id}`).

### 11.2 Append-Only Audit Trail & Security (OT21)
- **Immutable Ledger:** Append-only audit table recording all sensitive operations (auth, status transitions, transfers, configuration changes).
- **Strictly No Mutation:** Zero `PUT`, `PATCH`, or `DELETE` endpoints exist for audit records.
- **Login Rate Limiter:** 5 consecutive failed login attempts trigger HTTP `429 Too Many Requests` with a mandatory `Retry-After` header.

### 11.3 Evaluator Demo Personas Switcher (OT25)
- **Quick-Switch Panel:** Located in the Users Admin screen (`/users`), allowing evaluators to copy seeded credentials for each role:
  - **Requester:** `sarah@agency.com` (Skyline Travel)
  - **Support Agent:** `alex@opsdesk.internal` (APAC/Americas)
  - **Escalation Manager:** `escalation@opsdesk.internal`
  - **Ops Lead:** `lead@opsdesk.internal`
  - **System Admin:** `admin@opsdesk.internal`
- **Environment Password:** All demo accounts use the password configured in `OPSDESK_DEMO_PASSWORD` (default: `DemoPass123!`).



