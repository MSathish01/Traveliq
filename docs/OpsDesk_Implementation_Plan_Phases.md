ar# OpsDesk: Phase-by-Phase Implementation Plan

**Product:** OpsDesk, a TBO-shaped operations ticketing platform (Zendesk Automation topic, VOYAGEHACK 4.0)
**Purpose of this file:** one end-to-end plan to build the **entire application** in ordered phases so that **every MVP in the problem statement PDF is satisfied**, followed by an innovation layer.
**Not in this file:** who does which task. Split the checklists among your team however you like.
**Written:** 15 Nov 2026

> **How to use this plan:** build one phase at a time. Each phase ends with a **demoable result and exit checks**. Do not start the next phase until the exit checks pass. Every phase follows the same loop: **data, then API, then screen, then test, then seed data, then demo**.

---

## 1. Summary

### 1.1 What we are building
OpsDesk replaces isolated tickets with **context-rich, travel-aware operations cases**: linked by agency and TBOH, routed by reality (region, priority, availability), escalated on purpose, and run on the trip clock (check-in and LCD).

### 1.2 Delivery strategy
1. **Phases 0 to 7** satisfy **all seven MVPs** (MVP-1 to MVP-7) and the technical expectations in the PDF.
2. **Phase 8** adds the innovation layer (Smart Intake, Trip-Clock Urgency, Case Memory and more).
3. **Phase 9** integrates, measures, documents and packages the demo and deliverables.
4. **Phase 10** is optional stretch.

### 1.3 Phase overview

| Phase | Name | Satisfies | Result you can demo |
|---|---|---|---|
| 0 | Setup and decisions | Technical expectations (start) | Running empty app, repository, contracts |
| 1 | Foundation | MVP-7 (basic), persistence | Login as each role; seeded data; app shell |
| 2 | Context-rich tickets | **MVP-1** | Create a ticket, see status flow, timeline, intent suggestion, linked prior tickets |
| 3 | Routing and ownership | **MVP-2** | Ticket routes with a reason; five queue views; assign, reassign, unassign |
| 4 | Side conversations | **MVP-3** | Supplier thread with explicit recipients that survive a transfer |
| 5 | Travel-aware SLA and escalation | **MVP-4** | At-risk and breached badges; escalate to an Escalation Manager queue |
| 6 | Insights and data access | **MVP-5, MVP-6** | Top themes with samples; export beyond 3,000 rows; retention stance |
| 7 | Roles hardening and quality | **MVP-7**, technical expectations | Isolation tests, empty, loading and error states, security checks |
| 8 | Innovation layer | Our differentiators | Smart Intake, Trip-Clock and Save Window, Case Memory, Thread Passport polish, Auto-Acknowledge, Replay |
| 9 | Integration, proof and release | Deliverables, journeys A to E | Measured results, README, demo script, video, final package |
| 10 | Stretch (optional) | PDF nice-to-haves | Polling dashboard, webhooks, CSAT, canned replies |

---

## 2. Requirement coverage map

Every item in the PDF is mapped to the phase that delivers it. Tick each row when its tests pass.

| PDF requirement | Delivered in phase | Tests |
|---|---|---|
| MVP-1: create tickets with title, description, agency, TBOH, priority, intent, check-in and LCD | 2 | OT01 |
| MVP-1: link by TBOH, agency and/or intent with no third-party app | 2 | OT03, OT04 |
| MVP-1: intent taxonomy with manual select plus auto-suggest (approach documented) | 2 | OT05 |
| MVP-1: status flow New, Open, Pending, Escalated, Resolved, Closed | 2 | OT02 |
| MVP-1: activity timeline for status, assignment, links, escalations | 2 (extended in 3, 5) | OT02 |
| MVP-2: assign, reassign, unassign with clear ownership | 3 | OT07 |
| MVP-2: beyond FIFO and LIFO using at least two of region, time window, priority, availability | 3 (we use all four) | OT06 |
| MVP-2: views triage, my queue, by region, by intent, linked-case | 3 | OT08 |
| MVP-2: show why a ticket was routed | 3 | OT06 |
| MVP-3: side conversations with an explicit recipient list | 4 | OT09 |
| MVP-3: recipients stay correct after transfer or reassignment | 4 | OT10 |
| MVP-3: internal notes distinct from external replies | 4 | OT11 |
| MVP-4: SLA from priority plus check-in or LCD proximity (optional calendar flag) | 5 | OT12 |
| MVP-4: at-risk and breached indicators on the queue | 5 | OT13 |
| MVP-4: escalate to Escalation Manager as a first-class action; owner or queue changes; on timeline | 5 | OT14 |
| MVP-5: tag or extract themes | 6 | OT16 |
| MVP-5: insights view with top themes this week and sample tickets | 6 | OT16 |
| MVP-5: optional suggested link to product or bug | 6 | OT16 |
| MVP-5: stretch, AI assist that uses linked history | 8 (Story so far, Case Memory) | OT28 |
| MVP-6: persist tickets; refresh must not wipe the queue | 1 (verified in 6) | OT18 |
| MVP-6: export or API not capped like a 3K-row UX; document scaling | 6 | OT17 |
| MVP-6: clear retention and archival stance | 6 | OT17 |
| MVP-7: requester sees own tickets; agent sees organisation queues; EM sees escalation queue; lead views | 1 (basic), 7 (hardened) | OT19, OT20 |
| MVP-7: demo auth documented; other agencies' data never exposed | 1, 7, 9 | OT19 |
| Technical: working demo, README with stack and run steps | 9 | OT27 |
| Technical: durable storage for tickets, links, comments, side conversations | 1 to 6 | OT18 |
| Technical: empty, loading and error states on main screens | 7 | OT25 |
| Technical: security basics (no hardcoded secrets, validate input, least privilege) | 0, 7 | OT21 |
| Deliverables: runnable app, README, 3 to 5 minute demo script, optional architecture and cost contrast | 9 | review |
| Seed data: 3+ agencies, repeat TBOH, SLA at-risk or breached, transferred ticket with active supplier conversation, EM queue items, theme tags | 1 (v1), 9 (final) | OT03, OT10, OT13, OT14, OT16 |
| Demo journeys A to E | 9 | OT27 |
| Assumptions documented (demo login, simulated availability and calendars, intent model type, single organisation) | 9 | review |

---

## 3. Technology and architecture

### 3.1 Stack (no mandate in the PDF; this is the simplest workable choice)

| Layer | Choice | Reason |
|---|---|---|
| Backend | Python 3.11+, FastAPI, Pydantic, SQLAlchemy, Alembic | Fast to build; automatic API documentation; strong validation |
| Database | SQLite (WAL mode) for the demo; PostgreSQL as the scale plan | No server to install; the same code works with PostgreSQL |
| Background work | A small scheduler loop (for example APScheduler or an async task) | SLA ticks, simulated message delivery, archive job |
| Frontend | React, TypeScript, Vite, Tailwind CSS, React Query, Recharts | Fast screens; server data caching; simple charts |
| Tests | pytest (backend), Vitest and Testing Library (components), Playwright (end-to-end) | Covers all layers |
| Optional ML | scikit-learn for intent; sentence-transformers (all-MiniLM-L6-v2) for similarity (Phase 8) | Small, runs on a laptop |
| Packaging | One command to start (script or container file) | PDF asks for a runnable app |

Check that every library and model licence allows commercial use and list them in the README. Name any AI coding assistants used.

### 3.2 Architecture

```
Browser (React)
  Requester portal | Agent workbench | Escalation Manager | Lead and admin
        |  REST API (JSON), cookie or token session
FastAPI application (modular, one codebase)
  auth_access   : login, roles, object-level access, audit
  tickets       : create, status flow, timeline, assignment, views
  linking       : TBOH, agency and intent rules (+ similarity later)
  intent        : taxonomy, suggestion
  routing       : shifts, scoring, reasons
  conversations : side threads, recipients, messages, outbox
  sla           : windows, clock, states, escalations, calendars
  insights      : themes, weekly aggregation
  data_access   : export, archive, retention
  intake        : smart intake gate, auto-acknowledge   (Phase 8)
  lab           : simulation clock, replay, cost view     (Phase 8)
        |
SQLite file (demo)  -->  PostgreSQL + read replica + background exports (scale plan)
Scheduler loop: SLA clock, outbox delivery, archive job
```

### 3.3 Folder layout

```
opsdesk/
  backend/app/    auth_access/ tickets/ linking/ intent/ routing/ conversations/
                  sla/ insights/ data_access/ intake/ lab/ core/ (config, db, logging)
  backend/tests/
  frontend/src/   foundation/ features/ (tickets, queues, conversations, sla, insights,
                  reports, intake, admin) api/ hooks/ tests/
  seed/           generate_seed.py  seed_config.yaml
  docs/           README.md architecture.md scaling.md demo_script.md assumptions.md
  scripts/        start, test, seed, measure
```

### 3.4 Core data model

| Table | Key fields |
|---|---|
| `users` | id, name, email, password_hash, role, agency_id (for requesters), regions, active |
| `agencies` | id, name, region, country, tier |
| `tickets` | id, ref, agency_id, requester_id, tboh, title, description, priority, intent, intent_source, region, check_in_at, lcd_at, status, owner_id, queue, theme_ids, due_at, created_at, updated_at, closed_at |
| `ticket_links` | id, ticket_id, linked_ticket_id, rule (L1, L2, L3, SIM), strength, similarity, created_by |
| `timeline_events` | id, ticket_id, type, actor_id, summary, metadata, created_at |
| `agent_shifts` | id, user_id, regions, start_time, end_time, availability (online, away, offline), capacity |
| `routing_decisions` | id, ticket_id, agent_id, score, breakdown, reason, created_at |
| `side_conversations` | id, ticket_id, kind (supplier or agency), subject, created_by, status |
| `side_recipients` | id, conversation_id, kind (external_email, internal_user, role_ref), value, active |
| `side_messages` | id, conversation_id, visibility (internal or external), body, author_id, created_at |
| `outbox` | id, message_id, recipient, status (queued, sent, delivered, failed), attempts, error |
| `transfer_reviews` | id, ticket_id, conversation_id, before, after, applied_at |
| `sla_state` | ticket_id, window_minutes, start_at, due_at, state (on_track, at_risk, breached), urgency_score |
| `region_calendar` | region, date, label |
| `escalations` | id, ticket_id, from_owner_id, manager_id, reason_code, note, created_at, returned_at |
| `themes`, `ticket_themes` | theme list, tags per ticket, product or bug link |
| `archive_tickets` | copy of closed tickets older than the retention age |
| `audit_events` | id, actor_id, action, object_type, object_id, metadata, created_at (append-only) |
| `config_versions` | version, config (routing weights, SLA table, intake thresholds), active |
| Phase 8: `intake_assessments`, `intake_actions`, `auto_replies`, `templates` | Score, colour, reason codes, overrides, acknowledgements |

### 3.5 Assumptions to record from day one
These are written in `docs/assumptions.md` and the README.

| Assumption | Why |
|---|---|
| TBOH format is configurable (pattern in config) | The PDF does not give the format |
| LCD is treated as a travel deadline date (likely last cancellation date); confirm with the organizers | PDF does not expand it |
| Intent list below is our own taxonomy | The PDF requires a taxonomy but does not define it |
| SLA windows and multipliers are tunable demo values, not TBO policy | PDF gives drivers, not numbers |
| Agent availability, shifts and regional calendars are simulated | PDF allows simulation |
| Demo login instead of a real identity provider; single TBO organisation | PDF allows both |
| All data is synthetic | No real data |

---

## 4. Domain rules (the logic to implement)

### 4.1 Intent taxonomy and suggestion

| Intent | Examples of signals |
|---|---|
| refund | refund, not credited, money back |
| cancellation | cancel, cancellation charge |
| amendment | change dates, modify booking, name change |
| voucher_confirmation | voucher, confirmation not received |
| payment_issue | payment failed, double charge |
| inventory_sync | room not available, rate mismatch, stock |
| supplier_issue | supplier not responding, supplier confirmation |
| check_in_issue | guest at hotel, check-in refused |
| special_request | extra bed, late arrival, dietary |
| other | anything else |

**Suggestion method:** weighted keyword and phrase rules, plus features such as a TBOH pattern present, and the words near check-in. Confidence is the top score divided by the sum of scores. Below 0.50 the suggestion is "other" and marked uncertain. The agent can always choose manually and the choice is stored as `manual`. Optional upgrade: TF-IDF with logistic regression trained on seed tickets. Report accuracy only on held-out seed tickets and say they are synthetic.

### 4.2 Status flow

| From | Allowed next |
|---|---|
| New | Open |
| Open | Pending, Escalated, Resolved |
| Pending | Open, Escalated, Resolved |
| Escalated | Open, Pending, Resolved |
| Resolved | Closed, Open (reopen) |
| Closed | none (a new linked ticket is created instead) |

Every change writes a timeline event. Invalid jumps return a clear error.

### 4.3 Linking rules

| Rule | Condition | Strength | Behaviour |
|---|---|---|---|
| L1 | Same TBOH | Strong | Auto-linked |
| L2 | Same agency and same intent within 30 days | Medium | Auto-linked |
| L3 | Same agency, different intent, within 7 days | Weak | Shown as a suggestion only |
| SIM (Phase 8) | Text similarity at or above a tuned threshold within the same agency | Medium | Auto-linked with similarity score shown |

Each link stores its reason. Agents can link and unlink manually; both go on the timeline. Agents see prior contacts in the Linked cases panel and the linked-case view.

### 4.4 Routing

1. **Eligibility:** agent is active, in shift, availability is online or away, and load is below capacity.
2. **Score** (weights are config): region match 40, availability 25, free capacity 20, intent skill 15.
3. Highest score wins; ties go to lower load, then lower agent id (so results are repeatable).
4. If no one is eligible, the ticket stays in **Triage** with the reason "No available agent in region".
5. Store the **reason sentence**, for example: "Routed to Asha: region South-East Asia match, online, load 2 of 6, refund skill."
6. **Queue order** (replaces FIFO and LIFO): priority (high first), then urgency (higher first, Phase 8), then created time (oldest first).

Covers all four PDF dimensions: region, time window (shift), priority and availability.

### 4.5 Side conversations and recipients

| Recipient kind | Meaning | On ticket transfer |
|---|---|---|
| external_email | Supplier or agency address | Unchanged |
| internal_user | A named colleague | Unchanged, flagged if it is the previous owner |
| role_ref | A role such as `ticket_owner` | Re-resolved to the new owner |

- Recipients belong to the **thread**, not the ticket's group.
- External replies are sent only to the thread's active recipients; at least one is required.
- Internal notes have no recipients and never reach the outbox.
- On transfer: build a before and after list, apply role_ref changes, save a transfer review, write a timeline event, and show a review dialog.
- Delivery is simulated through the outbox (queued, sent, delivered, failed).

### 4.6 SLA and urgency

| Priority | Base resolution window |
|---|---|
| Urgent | 4 hours |
| High | 8 hours |
| Normal | 24 hours |
| Low | 48 hours |

| Time to the earlier of check-in or LCD | Multiplier |
|---|---|
| Under 24 hours | x 0.25 |
| Under 72 hours | x 0.5 |
| Under 7 days | x 0.75 |
| 7 days or more, or none | x 1 |

- Window = base x multiplier, minimum 30 minutes. `due_at = start + window`, skipping any regional holiday days (flag in `region_calendar`).
- State: **on track** under 75 percent used, **at risk** from 75 percent, **breached** at 100 percent.
- The simulation clock lets the demo move time forward; the scheduler recomputes state every minute.

### 4.7 Escalation

- Action: `POST /tickets/{id}/escalate` with reason code and note (required).
- Manager choice: Escalation Managers covering the ticket's region with the fewest open escalations (or the one the agent picks).
- Effects: status Escalated, queue `escalation`, owner becomes the manager, previous owner stored, timeline event, notification flag.
- Manager actions: work the ticket, **return to operations** (owner restored or re-routed), resolve.

### 4.8 Themes

Fixed theme list: refund delay, inventory sync, special request, payment failure, voucher issue, cancellation policy, supplier no response, other. Rule-based tagging at creation, editable by agents. The Insights page counts tickets per theme for the current week versus the previous week and shows sample tickets.

### 4.9 Data access, retention and archival

- All list endpoints use cursor paging (page size up to 1,000).
- **Export** streams CSV in chunks using keyset paging on id, with filters, and has no row cap.
- **Retention stance for the demo:** tickets closed longer than 90 days (configurable) move nightly to `archive_tickets`; they remain searchable by TBOH; nothing is deleted in the demo.
- **Scale plan (written in `docs/scaling.md`):** PostgreSQL with indexes on TBOH, agency, status, due time and created time; exports as background jobs writing files to object storage; read replica for reports; change events and webhooks (or change data capture) for near-real-time sync; polling for the demo dashboard.

### 4.10 Roles and access

| Role | Can do |
|---|---|
| Requester (agency) | Create tickets; view and comment on **own agency's** tickets only |
| Agent | See organisation queues; assign, reassign, unassign; side conversations; escalate; update status |
| Escalation Manager | See the escalation queue; work and return escalated tickets; escalate actions |
| Lead | All agent views plus dashboard, insights, reports and export, configuration |
| Admin (may be combined with Lead) | Users, demo accounts, configuration |

Object-level rule: a requester can never read, search or export another agency's tickets.

### 4.10b Priority and queue defaults
Priority values: Urgent, High, Normal, Low. Default priority is chosen by the requester or agent; the intent can suggest a higher priority (for example check-in issue). Trip-Clock urgency (Phase 8) refines ordering without replacing priority.

---

## 5. Screens and API

### 5.1 Screens (build in the phase shown)

| Screen | Route | Who | Phase |
|---|---|---|---|
| Login | `/login` | Everyone | 1 |
| App shell, navigation, role-based menu | all | Everyone | 1 |
| New Ticket | `/tickets/new` | Requester, Agent | 2 |
| My Tickets and My Ticket Thread | `/my/tickets` | Requester | 2 |
| Queues: tabs Triage, My queue, By region, By intent, Linked cases | `/queues` | Agent, Lead | 3 |
| Ticket Detail: header, details, timeline, linked cases, routing reason | `/tickets/:id` | Agent, Lead, EM | 2, 3 |
| Ticket Detail panels: Side conversations; SLA and escalation; Themes | `/tickets/:id` | Agent, Lead, EM | 4, 5, 6 |
| Escalation Queue | `/escalations` | EM, Lead | 5 |
| Insights | `/insights` | Lead | 6 |
| Reports and Export | `/reports` | Lead | 6 |
| Lead Dashboard (queue health, SLA risk, urgent items) | `/dashboard` | Lead, Agent, EM | 5 (basic), 7 (complete) |
| Users and Demo Accounts, Config, Audit Log | `/admin/*` | Admin, Lead | 7 |
| System pages 403, 404, 500 | `/403` etc. | Everyone | 7 |
| Intake Review, Auto-Reply Templates | `/intake`, `/auto-reply` | Lead | 8 |
| Lab: simulation clock, Replay, Cost View | `/lab` | Lead | 8 |

Every screen needs a **loading**, **empty** and **error** state and must show status with text and an icon as well as colour.

### 5.2 API by phase

| Phase | Endpoints |
|---|---|
| 1 | `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`, `GET /users` |
| 2 | `POST /tickets`, `GET /tickets`, `GET /tickets/{id}`, `PATCH /tickets/{id}`, `POST /tickets/{id}/status`, `GET /tickets/{id}/timeline`, `GET`, `POST` and `DELETE /tickets/{id}/links`, `POST /intents/suggest` |
| 3 | `POST /tickets/{id}/assign`, `POST /tickets/{id}/unassign`, `GET /queues/{view}`, `GET /tickets/{id}/routing`, `PUT /agents/{id}/shift` |
| 4 | `POST /tickets/{id}/conversations`, `GET /tickets/{id}/conversations`, `POST` and `DELETE /conversations/{id}/recipients`, `POST /conversations/{id}/messages`, `POST /tickets/{id}/transfer`, `GET /tickets/{id}/transfer-reviews` |
| 5 | `GET /tickets/{id}/sla`, `POST /tickets/{id}/escalate`, `POST /tickets/{id}/return`, `GET /escalations`, `POST /sim/clock`, `GET /region-calendar` |
| 6 | `GET /insights/themes`, `PATCH /tickets/{id}/themes`, `PUT /themes/{id}/link`, `GET /reports/export`, `GET /reports/summary`, `POST /archive/run` |
| 7 | `GET /audit`, `GET` and `POST /config`, dashboard summary endpoint |
| 8 | `/intake/*`, `/auto-reply/*`, `POST /replay/run`, `GET /lab/cost` |

**Conventions:** JSON, cursor paging (`limit`, `cursor`), consistent error format `{ "error": { "code", "message", "correlation_id" } }`, role and agency checks on every route, input validated with Pydantic.

### 5.3 Example requests

**Create ticket**
```json
POST /tickets
{ "title": "Refund not received",
  "description": "Refund for booking still not credited after 10 days.",
  "tboh": "TBOH-100245", "priority": "high", "intent": "refund",
  "check_in_at": "2026-12-05T14:00:00Z", "lcd_at": "2026-12-01T23:59:00Z" }
```
Response includes: ticket, suggested intent with confidence, linked tickets with rules, SLA due time, routing result with reason.

**Escalate**
```json
POST /tickets/812/escalate
{ "reason_code": "CHECKIN_IMMINENT", "note": "Guest arrives in 6 hours, supplier silent." }
```

**Transfer with recipient review**
```json
POST /tickets/812/transfer
{ "new_owner_id": 41, "note": "Handing over to the Gulf desk" }
```
Response: transfer review listing each side conversation's recipients before and after.

---

## 6. Seed data specification (all synthetic)

Build the seed generator in Phase 1 (version 1) and complete it in Phase 9. One command creates everything and can be re-run.

| Seed item | Detail | PDF reason |
|---|---|---|
| Agencies | At least 4 fictional agencies in different regions | 3+ agencies; isolation tests |
| Users | Requesters per agency, 6 agents across regions with shifts, 2 Escalation Managers, 1 lead, 1 admin | Roles |
| "Same refund, three contacts" | One agency, one TBOH, refund intent, three tickets over several days | Journey A |
| Mix of regions and priorities | 100+ tickets across regions, all four priorities, varied check-in and LCD dates | Journey B |
| SLA states | 2 or 3 tickets at risk or breached | Journey D |
| Transferred ticket | One ticket with an active supplier side conversation and a role-bound recipient | Journey C |
| Escalation queue | 1 or 2 tickets already escalated to a manager | Journey D |
| Themes | Theme tags spread across tickets, including recurring themes this week | Journey E |
| Bulk set | 50,000 rows flagged `bulk` for export and archive tests | Problem 6 |
| Intake examples (Phase 8) | Normal, repeated, flood, spam burst, abusive | Smart Intake tests |
| Labelled set | About 60 tickets with expected links and intents for measurement | Measurement |

Demo accounts (password set from environment, never in the repository) are listed in the README.

---

## 7. Phase plan

Each phase: **Goal, Build, Deliverables, Exit checks**. Effort is relative: S small, M medium, L large.

### Phase 0: Setup and decisions (S)

**Goal:** a running skeleton and agreed contracts so nothing is blocked later.

**Build**
- [ ] Confirm stack (Section 3), repository, folders, branch rules, task board.
- [ ] Backend skeleton (FastAPI), frontend skeleton (React), database connection, migrations, environment-based configuration.
- [ ] One-command start script that launches both.
- [ ] CI that runs lint and tests on every push; secret scanning.
- [ ] Write `docs/assumptions.md` (Section 3.5) and the first draft of the API contract (OpenAPI is generated by FastAPI).
- [ ] Design tokens: colours, spacing, icon set, status badge rules, state patterns.
- [ ] Decide TBOH pattern, intent list, theme list, priority names (configurable).

**Deliverables:** empty app that starts and shows "OpsDesk"; README stub with run steps.

**Exit checks:** a new person can clone, run one command and see the app; CI is green; no secrets in the repository.

---

### Phase 1: Foundation (M)

**Goal:** a secure base with data, login, roles, shared screens and first seed data.

**Build**
- [ ] Migrations for users, agencies, tickets (basic), timeline, audit, config.
- [ ] Password hashing, login, logout, session or token, `GET /auth/me`.
- [ ] Role checks and **object-level access** middleware (requester limited to own agency).
- [ ] Audit service that records important actions.
- [ ] Seed generator v1: agencies, users in all roles, a few tickets.
- [ ] App shell: navigation by role, route guard, top bar, shared components (table, filters, dialogs, toast, empty, loading and error states, form field).
- [ ] Login page and role-based landing pages.

**Deliverables:** log in as each role and see a role-appropriate empty shell with seeded users.

**Exit checks:** a requester gets 403 or 404 for another agency's ticket (OT19 started); data survives restart; shell states work.

---

### Phase 2: MVP-1 Context-rich tickets (L)

**Goal:** create rich tickets, see history and prior contacts, and classify intent.

**Build**
- [ ] **Create ticket** API and screen with all fields: title, description, agency (from the requester or chosen by an agent), TBOH, priority, intent, check-in, LCD; validation with clear messages.
- [ ] **Status flow** with the allowed transitions (Section 4.2).
- [ ] **Timeline:** every status change, assignment, link and escalation event stored and displayed.
- [ ] **Intent taxonomy and suggestion** (Section 4.1): suggestion with confidence on the create screen and the detail page; manual select overrides and is recorded.
- [ ] **Linking:** rules L1, L2, L3 run on create and on update; Linked cases panel shows prior tickets with reason and strength; manual link and unlink.
- [ ] My Tickets list and thread for requesters.
- [ ] Detail page v1: header, details, timeline, linked cases.
- [ ] Document the intent approach in the README.

**Deliverables:** an agency opens a refund ticket for a TBOH and the agent sees two earlier tickets on the same TBOH or intent with an intent suggestion (Journey A, first half).

**Exit checks:** OT01, OT02, OT03, OT04, OT05; timeline shows each action; unlinking works and is logged.

---

### Phase 3: MVP-2 Routing and ownership (M)

**Goal:** route by reality and show why.

**Build**
- [ ] Agent shifts and availability (simulated) with capacity; an admin or lead can change availability.
- [ ] **Routing scorer** (Section 4.4) with config weights, eligibility rules, deterministic ties, reason sentence stored.
- [ ] Routing runs when a ticket is created or when it returns to triage.
- [ ] **Assign, reassign, unassign** actions with owner always visible; each writes a timeline event.
- [ ] **Queues page** with tabs: Triage (unassigned), My queue, By region, By intent, Linked cases; filters and sorting by priority then created time.
- [ ] Routing reason card on the detail page.
- [ ] Routing tab in config (weights).

**Deliverables:** an urgent ticket routes to the right regional agent with a visible reason; all five views work (Journey B).

**Exit checks:** OT06, OT07, OT08; no eligible agent leaves the ticket in Triage with a reason; the same inputs always route the same way.

---

### Phase 4: MVP-3 Side conversations (L)

**Goal:** supplier and agency threads that stay correct through transfers.

**Build**
- [x] Tables and API for side conversations, recipients (external, internal, role-bound) and messages.
- [x] **Explicit recipient list** per thread (not the ticket group); validation for email format and at least one recipient for an external reply.
- [x] **Internal notes** versus **external replies** with visible labels; internal notes never reach the outbox.
- [x] **Outbox** with simulated delivery (queued, sent, delivered, failed) and retry limits.
- [x] **Transfer action:** reassigning a ticket triggers the recipient re-check (Section 4.5), saves a transfer review, writes a timeline event and returns the before and after list.
- [x] Side conversation panel and a Recipient review dialog on the detail page.
- [x] Seed: one transferred ticket with an active supplier conversation.

**Deliverables:** start a supplier thread, add explicit recipients, transfer the ticket, and the role-bound recipient now points to the new owner while the supplier email is unchanged (Journey C).

**Exit checks:** OT09, OT10, OT11; a failed delivery is visible and retryable; transfer review stored.

---

### Phase 5: MVP-4 Travel-aware SLA and escalation (L)

**Goal:** urgency from the trip dates, visible risk, and a first-class escalation path.

**Build**
- [x] **SLA engine** (Section 4.6): window from priority and check-in or LCD multiplier; due time; skipping regional holidays from `region_calendar`.
- [x] Scheduler recalculates state every minute: on track, at risk (75 percent), breached.
- [x] **Simulation clock** control so the demo can move time forward.
- [x] **At-risk and breached badges** on the queue rows, ticket detail and dashboard.
- [x] **Escalate action** with required reason; manager selection by region and workload; status Escalated, queue `escalation`, owner becomes the manager; timeline event.
- [x] **Escalation Queue** page for managers; actions: work, return to operations, resolve.
- [x] SLA tab in config (table values).
- [x] Lead dashboard v1: queue counts, SLA at risk and breached, escalations.
- [x] Seed: 2 or 3 at-risk or breached tickets; 1 or 2 escalated tickets.

**Deliverables:** move the clock, a ticket near check-in turns at risk, escalate it, the manager works it from the escalation queue (Journey D).

**Exit checks:** OT12, OT13, OT14; escalation appears on the timeline; return to operations works.

---

### Phase 6: MVP-5 Insights and MVP-6 Data access (L)

**Goal:** turn conversations into insights and make ops data easy to extract.

**Build: insights (MVP-5)**
- [x] Theme list and **rule-based tagging** at creation; agents can edit tags.
- [x] **Insights page:** top themes this week, comparison with last week, sample tickets, count of agencies affected.
- [x] **Suggested product or bug link** field per theme.

**Build: data access (MVP-6)**
- [x] Confirm all data is stored in the database (no in-memory state) and survives restarts.
- [x] **Streaming CSV export** with filters, keyset paging, no row cap; test with the 50,000-row bulk set and compare the count.
- [x] **Reports page** with summary figures and an Export button that shows progress and the final row count.
- [x] **Archive job** and retention stance (Section 4.9); archived tickets searchable by TBOH.
- [x] Write `docs/scaling.md`: PostgreSQL, indexes, background export jobs, read replica, change events and webhooks for near-real-time sync.

**Deliverables:** a lead opens Insights with themes and samples, then exports more than 3,000 rows (Journey E).

**Exit checks:** OT16, OT17, OT18; export row count equals the database count for the same filter.

---

### Phase 7: MVP-7 Roles hardening and technical expectations (M)

**Goal:** prove access control, safe behaviour and polish on every main screen.

**Build**
- [x] Complete the **role matrix** (Section 4.10) on every endpoint and screen; hide actions a role cannot do and also refuse them on the server.
- [x] **Isolation tests:** requester cannot read, search, export or link to another agency's tickets.
- [x] Input validation everywhere; output escaping; restrictive CORS; login rate limit; no secrets in the repository.
- [x] **Empty, loading and error states** on all main screens; retry buttons; friendly messages.
- [x] Audit page, users and demo accounts page, config page shell, system pages.
- [x] Complete the lead dashboard.
- [x] Accessibility basics: status shown by text and icon, keyboard use, visible focus.
- [x] Demo accounts documented in the README (passwords from environment).

**Deliverables:** every role sees exactly what the PDF says; all main screens handle empty, slow and failing cases.

**Exit checks:** OT19, OT20, OT21, OT25; security checklist (Section 9) passes.

---

### Phase 8: Innovation layer (L)

**Goal:** go beyond the PDF with features that make OpsDesk stand out. Build in this order; stop when time is short (cut order in Section 12).

#### 8A. Trip-Clock Urgency and Save Window
- [x] Urgency score 0 to 100 from priority, hours to check-in or LCD, share of SLA used, agency tier; breakdown shown in the UI; weights in config.
- [x] Queue sorts by priority, then urgency, then created time.
- [x] **Save Window:** estimate finish time from queue size and typical handling time per intent; show "will breach in N minutes"; one-click escalate.
- [x] Tests: OT15.

#### 8B. Thread Passport polish
- [x] Pre-send check warns about inactive recipients or recipients changed by a transfer.
- [x] Clear before and after panel in every transfer review.

#### 8C. Smart Intake Gate
- [x] Scoring function (pure and deterministic) with capped groups: frequency 20, duplicate 20, content 25, behaviour 20, account 15; thresholds 0 to 30 Green, 31 to 69 Yellow, 70 to 100 Red.
- [x] Rules: repetition alone cannot exceed 40 points; authenticated verified agencies are capped at Yellow unless a hard rule fires; hard rules for blocklisted senders and malicious links; **flood rule** holds only surplus copies and keeps the first as canonical.
- [x] Sources: web form, API and simulated email-to-ticket; rate limits per agency and source.
- [x] **Intake Review page:** Yellow and held items with reason codes, score breakdown, release, mark spam, override (reason required); nothing is ever deleted.
- [x] Tests: OT22, OT23.

#### 8D. Smart Auto-Acknowledge
- [x] Approved acknowledgement templates with reference number; no answers on sensitive topics; one acknowledgement per duplicate group; no reply to automated senders; kill switch; reply budget.
- [x] Tests: OT24.

#### 8E. Case Memory
- [x] Similarity search inside the same agency using token overlap and intent clusters; threshold tuned on the labelled set; similar tickets shown with score and reason.
- [x] **Story so far** panel built from a template (dates, intents, outcomes) so it cannot invent facts.
- [x] Tests: OT28.

#### 8F. Insight-to-Backlog
- [x] Rank themes by agencies affected and urgency; button drafts a product or bug item with sample tickets.

#### 8G. Routing Replay and Cost View
- [x] **Replay** script runs the same seeded day with FIFO and with OpsDesk routing and writes a results table; same seed gives the same result (OT26).
- [x] **Cost View:** measured hosting cost per ticket using a stated price list, beside a published add-on price with its source and date.

**Deliverables:** each innovation is demoable and labelled; configuration keeps all weights and thresholds visible.

**Exit checks:** OT15, OT22 to OT24, OT26, OT28 pass; Tier 1 tests still pass.

---

### Phase 9: Integration, proof and release (L)

**Goal:** make the whole system run end to end, measure it, document it and package the deliverables.

**Build**
- [x] Seed generator final version (Section 6); one command resets and loads everything.
- [x] End-to-end tests for **Journeys A to E** (OT27) plus the Smart Intake demo moment.
- [x] **Measurement scripts** (Section 10) run; fill the results table only from their output.
- [x] **README:** setup, one-command start, demo accounts, stack and licences, AI assistants used, feature checklist mapped to Problems 1 to 6, assumptions, scaling and retention notes.
- [x] **Demo script** of 3 to 5 minutes (Journey A, B, C, D, E and the Smart Intake moment).
- [x] Architecture diagram and the optional cost versus add-on contrast (measured figures only).
- [x] Recorded explainer video and backup recording guide.
- [x] Final regression, accessibility check, clean repository and commit history.
- [x] Prepare the 10-slide deck for the prototype round.

**Deliverables:** runnable application, README, demo script, measured results, video, deck.

**Exit checks:** a fresh clone runs with one command; all journeys pass; all Tier 1 rows in Section 2 are ticked; no unmeasured numbers appear anywhere.

---

### Phase 10: Stretch (optional, only if Phases 0 to 9 are complete)

- [ ] Dashboard auto-refresh by polling (PDF stretch).
- [ ] Webhooks for ticket create and update (PDF stretch).
- [ ] CSAT after resolve (PDF stretch).
- [ ] Canned replies with intent-aware suggestions (PDF stretch).
- [ ] Disruption Radar: simulate a supplier or flight problem and create linked cases for every affected TBOH.
- [ ] Triage Mode: keyboard-first review of intake items.
- [ ] Stronger auto-intent from conversation text.

---

## 8. Testing strategy

### 8.1 Layers
| Layer | Tool | What it covers |
|---|---|---|
| Unit | pytest | Status rules, link rules, intent suggestion, routing score, SLA window, recipient transfer, scoring function |
| API | pytest with a test client | Role checks, object-level access, validation, paging, export |
| Component | Vitest and Testing Library | Badges, tables, dialogs, forms, states |
| End to end | Playwright | Journeys A to E, role switching, export |
| Non-functional | Scripts | Export of 50,000 rows, list response time, restart persistence |

**Rules:** write the test table first for rules-based logic (routing, SLA, recipients); every phase adds its tests before the phase is closed; CI runs all tests on every push.

### 8.2 Test cases

| ID | What is checked | Phase |
|---|---|---|
| OT01 | Ticket created with all fields; clear validation errors | 2 |
| OT02 | Status flow enforced; each change on the timeline; invalid jumps blocked | 2 |
| OT03 | Same-TBOH tickets linked; agent sees two prior tickets | 2 |
| OT04 | Same agency and intent links as medium; weak links shown, not auto-linked | 2 |
| OT05 | Intent suggestion with confidence; manual choice overrides and is recorded | 2 |
| OT06 | Routing uses region, priority and availability; reason stored; deterministic | 3 |
| OT07 | Assign, reassign, unassign; owner visible; timeline entry | 3 |
| OT08 | Triage, my queue, region, intent and linked-case views are correct | 3 |
| OT09 | Side conversation keeps its own recipient list | 4 |
| OT10 | After transfer, role-bound recipients update, external unchanged, review saved | 4 |
| OT11 | Internal notes never reach the outbox or external recipients | 4 |
| OT12 | SLA window follows priority and check-in or LCD rule; holiday skipping | 5 |
| OT13 | At-risk at 75 percent and breached at 100 percent; badges on queue | 5 |
| OT14 | Escalation changes owner, queue and status; manager queue; reason required; return works | 5 |
| OT15 | Save Window flags a ticket before it breaches | 8 |
| OT16 | Themes tagged; Insights shows top themes with samples | 6 |
| OT17 | 50,000-row export completes with matching count; archive works | 6 |
| OT18 | Data survives restart and page refresh | 1, 6 |
| OT19 | Another agency's tickets unreachable by API and screen | 1, 7 |
| OT20 | Each role can do only what the PDF allows | 7 |
| OT21 | Validation holds; no secrets in the repository | 7 |
| OT22 | Repeated submissions are Yellow and never Red alone | 8 |
| OT23 | Spam burst is Red and held; recoverable; override audited | 8 |
| OT24 | One acknowledgement per duplicate group; automated senders ignored | 8 |
| OT25 | Empty, loading and error states on main screens | 7 |
| OT26 | Replay gives the same results for the same seed | 8 |
| OT27 | Journeys A to E run end to end | 9 |
| OT28 | Case Memory finds a reworded repeat | 8 |
| OT29 | Disruption Radar creates linked cases (stretch) | 10 |

---

## 9. Security and quality checklist

- [ ] Passwords hashed (for example bcrypt or argon2); demo passwords from environment, not the repository.
- [ ] Sessions or tokens expire; logout works; login attempts are rate limited.
- [ ] Every route checks role **and** object-level access (agency scope).
- [ ] All input validated (types, lengths, formats, allowed values); parameterised queries only.
- [ ] Output escaped on screens; links open safely; restrictive CORS.
- [ ] No secrets in code or in the repository (secret scanning in CI).
- [ ] Least privilege: agents cannot change configuration; requesters cannot see internal notes.
- [ ] Audit log is append-only and has no edit or delete route.
- [ ] No real personal data anywhere; all data labelled synthetic.
- [ ] Dependency and licence check; licences listed in the README.
- [ ] Error messages do not reveal internal details; every error has a correlation ID.

---

## 10. Measuring real results

**Rule:** every number shown to judges comes from a script in the repository, run on our synthetic seed data. Leave cells blank until measured and state that the data is synthetic.

| Metric | How it is measured | Baseline | OpsDesk |
|---|---|---|---|
| Linkage hit rate and false links | Labelled linked pairs in the seed | none today (isolated tickets) | |
| Intent suggestion accuracy | Held-out labelled tickets | | |
| SLA breaches on the replay day | Replay of the seeded day under FIFO and under OpsDesk routing | FIFO: | |
| Average wait before first owner | Same replay | FIFO: | |
| Breaches caught inside the Save Window | Replay with simulation clock | | |
| Recipient correctness after transfer | All transfer test cases | | |
| SLA badge correctness | Hand-labelled expected states | | |
| Smart Intake false positives; repetition-only never Red | Labelled intake set | | |
| Duplicate acknowledgements sent | Intake tests (must be zero) | | |
| Export capacity | Rows exported and seconds taken for the 50,000-row set | 3,000-row cap today | |
| Hosting cost per ticket | Stated price list and measured resource use | | |
| Journeys passing | End-to-end suite | | |

Do not claim improvements that a baseline run has not shown. SLA numbers, weights and thresholds are our assumptions and should be labelled that way.

---

## 11. Deliverables and documentation

### 11.1 PDF deliverables
1. **Runnable application:** one command start.
2. **README.md:** setup and run steps; demo accounts; stack and licences; AI assistants used; feature checklist mapped to Problems 1 to 6; assumptions; scaling and retention notes.
3. **3 to 5 minute demo script:** Journey A (linkage), B (routing), C (side conversation), D (SLA and escalate), E (insights and data), plus the Smart Intake moment.
4. **Optional:** architecture diagram; cost and complexity contrast versus per-add-on pricing (measured figures only).

### 11.2 Prototype round package (Unstop)
- GitHub repository with well-structured, working code and documentation on how to run and understand it.
- A 10-slide presentation.
- An explainer video of the workflow and key features.

**Suggested 10 slides:** (1) Title and one-line value; (2) Why today's ticketing falls short (the six problems); (3) OpsDesk vision; (4) Architecture; (5) Context, linkage and routing; (6) Side conversations, SLA and escalation; (7) Insights and data access; (8) Innovations; (9) Measured results; (10) Adoption, roadmap and what we cut.

### 11.3 Demo script (5 minutes)

| Time | Show | Proves |
|---|---|---|
| 0:00 | Same refund raised three times, three isolated tickets today | Problem 1 |
| 0:30 | Smart Intake gives a new ticket a colour and reasons; a flood is held and recoverable | Innovation |
| 1:15 | Journey A: refund ticket shows two earlier tickets, intent suggestion | Problem 1 |
| 2:00 | Journey B: urgent ticket routes with a reason | Problem 2 |
| 2:45 | Journey C: supplier thread; transfer; recipients stay correct | Problem 3 |
| 3:30 | Journey D: move the clock; at risk; Save Window; escalate; manager works it | Problem 4 |
| 4:15 | Journey E: themes with samples; export beyond 3,000 rows | Problems 5 and 6 |
| 4:45 | Measured results and what we cut | Proof |

---

## 12. Risks and cut order

| Risk | Mitigation |
|---|---|
| Scope too large | Finish Phases 0 to 7 first; they satisfy all MVPs |
| Rules misunderstood (TBOH, LCD, SLA) | Record assumptions; ask the organizers; keep everything in config |
| Wrong links or intents | Show reasons and confidence; humans can override |
| Recipient bugs after transfer | Test table first; visible before and after dialog |
| Smart Intake blocks a genuine agency | Verified agencies capped at Yellow; held items reviewed; override and audit |
| Slow export | Streaming and keyset paging; test with 50,000 rows early |
| Demo failure | Seed reset script, backup recording, rehearse |
| Unmeasured claims | Results table filled only by scripts |

**Cut order if time runs short (cut from the top):**
1. Phase 10 stretch items.
2. 8F Insight-to-Backlog drafting (keep the Insights page).
3. 8G Cost View.
4. 8E embedding similarity (keep rule-based links and the template Story).
5. 8D Auto-Acknowledge.
6. 8C Smart Intake: reduce to repeat and flood detection with the held queue.
7. **Never cut:** Phases 0 to 7, 8A Trip-Clock urgency badges, 8B Thread Passport check, Phase 9 deliverables.

---

## 13. Definition of done

**A feature is done when:** it works through the real API and screen; tests pass; empty, loading and error states exist; role and agency checks are in place; timeline and audit entries are written; seed data demonstrates it; the README line is added.

**A phase is done when:** every build item is ticked, the listed OT tests pass, the exit demo runs from a freshly seeded database, and earlier phases' tests still pass.

**The project is done when:** all rows in Section 2 are ticked, Journeys A to E run in the 5-minute script, the results table is filled from scripts, a fresh clone starts with one command, and the deliverables in Section 11 are ready.

---

## Appendix A: Smart Intake scoring cheat sheet (for Phase 8C)

| Group (cap) | Signals and points |
|---|---|
| Frequency (20) | 3 submissions in 10 min: 15; 4 to 5: 18; 6 or more: 20; 8 to 14 in 60 min: 12; 15 or more: 18 |
| Duplicate (20) | 1 earlier near-duplicate in 24 h: 8; 2: 16; 3 or more: 20; same text from 5 or more senders in 60 min: 20. A follow-up with a new TBOH, new attachment or about 25 percent new content is **not** a duplicate |
| Content (25) | Spam phrases 8; two or more links or a shortened link 8; link-heavy text 5; mild abuse 5; gibberish, all capitals or empty 4; hidden characters 5 |
| Behaviour (20) | Form filled in under 2 seconds 8; missing client token 6; machine-like timing 6; automation user agent 6; challenge failed 6 |
| Account (15) | Unverified sender 5; new source 5; one earlier confirmed spam 8; two or more 15 |
| Hard rules | Malicious link: minimum 85; blocklisted sender: 90; honeypot filled: 85; severe abuse or threat: 75 |
| Rules | Frequency plus duplicate never exceeds 40; verified agencies capped at 69; flood rule (default 25 near-identical in 60 minutes) holds only surplus copies and keeps the first as canonical; never delete |

Thresholds: 0 to 30 Green, 31 to 69 Yellow, 70 to 100 Red. All values are starting defaults and live in configuration.

## Appendix B: Phase exit demos at a glance

| Phase | Exit demo |
|---|---|
| 0 | Fresh clone starts with one command |
| 1 | Log in as each role; requester cannot open another agency's ticket |
| 2 | Create a refund ticket; see two prior tickets, intent suggestion, timeline |
| 3 | Urgent ticket routes with a reason; five queue views |
| 4 | Supplier thread survives a transfer |
| 5 | Clock forward; at risk; escalate; manager queue |
| 6 | Insights themes with samples; 50,000-row export |
| 7 | All roles and states verified; security checklist passes |
| 8 | Each innovation demoable; Tier 1 tests still pass |
| 9 | Full 5-minute demo on a freshly seeded system; measured results; deliverables ready |

## Appendix C: Questions to confirm with the organizers

1. Is the **Zendesk Automation** topic alone valid, and can the HR statement in the same PDF be ignored?
2. What does LCD stand for, and are there example SLA targets or region calendars?
3. Is there a sample TBOH format or ticket export?
4. Which format applies for the prototype round, and does the PDF's README and demo script requirement also apply?
5. Are there stack, hosting or data restrictions?

**Final reminder:** Phases 0 to 7 satisfy every MVP in the PDF. Do them first, prove them with tests, then add the innovation layer and measure it.
