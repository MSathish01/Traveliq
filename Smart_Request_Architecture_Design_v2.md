# Smart Request Classification, Prioritization & Auto-Reply System

## Architecture Design v2 (Document 3 of 3)

**Companion documents:** `Smart_Request_Requirements_Analysis.md` (why) and `Smart_Request_Implementation_Plan_v2.md` (how to build; scoring tables, test IDs T01 to T30).
**Architecture style:** modular monolith with asynchronous workers and clear module boundaries, so high-volume parts can be split out later.

> Numbers such as limits, thresholds and latency goals are **initial defaults** to be tuned, not validated results.

---

## 1. Goals and quality attributes

In priority order:

1. **Correctness and fairness:** never lose a genuine customer; repetition alone cannot cause Red.
2. **Explainability:** every score has reason codes, a breakdown and a version.
3. **Safety of automated replies:** approved content only, a safety gate, loop and back-scatter protection.
4. **Security and privacy:** object-level authorisation, data minimisation, hashed network identifiers.
5. **Reliability:** intake works even if analysis, AI or email providers are down; no duplicate sends.
6. **Operability:** configurable, observable, with kill switches and safe rollback.
7. **Scalability path:** start simple; scale workers and storage when volumes require it.

**Initial performance goals (to validate):** intake acknowledgement p95 under 500 ms; analysis and scoring p95 under 5 seconds from receipt; dashboard list p95 under 1 second at the expected volume.

## 2. System context

```mermaid
flowchart LR
    CUS[Customer] --> CH[Web form, API, Email, Mobile]
    CH --> SYS[Smart Request System]
    SYS --> MAIL[Email / messaging provider]
    SYS --> KB[Approved templates and knowledge base]
    SYS --> LLM[Optional language model service]
    SYS --> TI[Threat-intelligence / URL reputation]
    STAFF[Agents, leads, admins] --> SYS
    SYS --> OBS[Monitoring and alerting]
```

External dependencies are optional or replaceable. The core (intake, scoring, queues, templates) must work without the language model and without threat intelligence.

## 3. High-level architecture

```mermaid
flowchart TD
    CH[Channel adapters] --> GW[API gateway: auth, size limits, request ID]
    GW --> RL[Rate limiter]
    RL --> IN[Intake service]
    IN --> DB[(PostgreSQL)]
    IN --> OB[Outbox table]
    OB --> BUS[Job queue / broker]

    BUS --> AN[Analysis worker: normalise, signals]
    AN --> SC[Risk scoring engine]
    SC --> CL[Classification decision]
    CL --> DB
    CL --> PR[Priority and SLA engine]
    PR --> DB
    CL --> AP[Auto-reply policy engine]
    AP --> CP[Reply composer]
    CP --> KB[(Templates and knowledge)]
    CP -. optional .-> LLM[Language model]
    CP --> SG[Safety gate]
    SG -->|pass| OUT[Outbound message service]
    SG -->|needs approval| DR[Draft queue]
    SG -->|hold| HQ[Held queue]
    OUT --> CH

    DB --> UI[Workbench API and UI]
    DR --> UI
    HQ --> UI
    UI --> ACT[Agent and admin actions]
    ACT --> DB
    ACT --> AUD[(Audit log)]

    CFG[Config service: versioned rules] --> SC
    CFG --> AP
    RDS[(Redis: counters, locks)] --> RL
    RDS --> AN
    DB --> MET[Metrics and analytics]
```

**Flow summary**

1. A channel adapter converts the submission into one common request format.
2. The gateway authenticates, limits size and assigns a request ID; the rate limiter applies per-key limits.
3. Intake **stores the request before confirming receipt** and writes an outbox event in the same transaction.
4. A worker normalises text, computes signals, and the scoring engine produces score, colour and reason codes.
5. The priority engine independently computes priority and SLA due time.
6. The auto-reply policy decides: acknowledge, ask for details, draft for an agent, hand off, hold or stay silent.
7. The safety gate must pass before anything is sent automatically.
8. Staff work from the workbench; every action is audited.

## 4. Components

### 4.1 Channel adapters
Convert web, mobile, email and API submissions to one canonical format (channel, source reference, sender, subject, body, attachments metadata, headers). Validate channel-specific fields, keep the original unchanged, and for email keep the headers needed for loop detection.

### 4.2 API gateway and authentication
Authenticate customers and staff; enforce object-level authorisation; limit payload size; attach a correlation ID; require an `Idempotency-Key` for creating requests; return stable error codes.

### 4.3 Rate limiter
Per-key limits (customer, session, hashed IP) using the algorithm in 8.1. Emits a `RATE_LIMIT_HIT` signal and returns `429` with `Retry-After` at hard limits. Account-level keys are primary; IP is supporting only.

### 4.4 Intake service
Validates required fields, creates the canonical request record and a stable public reference, stores the original body, **persists before acknowledging**, collapses retries by idempotency key, and writes an outbox event in the same database transaction.

### 4.5 Signal analyzers
Pure, independently testable modules that return evidence and confidence, never a final verdict:
- **Frequency and duplicate analyzer:** burst and sustained counts, exact and near-duplicate matches, follow-up detection, cross-customer copies (8.2).
- **Content and spam analyzer:** spam phrases, link and URL checks, obfuscation, mild and severe abuse, low-quality text.
- **Behaviour analyzer:** form timing, client token, timing regularity, automation user agent, challenge results.
- **Account analyzer:** verification, age, disposable email, prior confirmed spam, trust level.

### 4.6 Intent classifier
Rules first (keywords, patterns, extracted booking references and dates), optional model assistance. Outputs intent, confidence and extracted fields used by priority and auto-reply. Customer text is untrusted input.

### 4.7 Risk scoring engine
A deterministic function: `score(signals, config_version) -> {score, colour, reason_codes, breakdown, hard_rule}` (8.3). Stores a new assessment per evaluation and never overwrites previous ones.

### 4.8 Classification decision service
Maps the score to Green, Yellow or Red, applies the trusted-customer cap, the flood rule and the canonical-request link, sets the lifecycle status and queue, and never deletes. Red items are held and recoverable.

### 4.9 Auto-reply policy engine
Implements the ordered decision algorithm (Plan 6.2) and outputs one of `AUTO_ACKNOWLEDGE`, `AUTO_ASK_CLARIFICATION`, `AUTO_ANSWER`, `DRAFT_FOR_AGENT`, `HUMAN_HANDOFF`, `HOLD_FOR_ADMIN` or `NO_REPLY`, plus the reason for the decision. Enforces the reply budget, cooldown and one-acknowledgement-per-duplicate-group rule.

### 4.10 Reply composer, knowledge retrieval and safety gate
- **Composer:** retrieves a versioned template or approved article; fills placeholders from validated fields; optionally asks a language model to draft from retrieved content only; falls back to the plain template if the model is unavailable.
- **Safety gate:** the final check (Plan 6.4): eligibility, grounding, no unsupported action claims, no extra personal data, approved link domains, verified recipient, duplicate and loop checks. Only a full pass allows automatic sending.

### 4.11 Outbound message service
Sends through the original channel with an idempotency key, records queued, sent, delivered, failed and bounced states, retries transient errors with limits, stops on permanent failures, and adds `Auto-Submitted: auto-replied` to automatic email replies.

### 4.12 Workbench (dashboard backend and UI)
Provides the request list with required columns, filters and priority sorting, the detail view with reason codes and timestamped history, draft approval, and the actions: assign, reply, link or merge, hold, release, mark spam, restore, override, reassess and blocklist management. Colour is always accompanied by text and icons.

### 4.13 Priority and SLA engine
Computes the priority score and level, SLA due time and breakdown (Plan 5), independent of risk. Sets the urgent-review flag for Yellow items at P1 and raises held-age alerts.

### 4.14 Config service
Stores versioned scoring, rate-limit, priority and auto-reply configuration; validates on publish; requires a second approver; supports instant rollback; exposes the active version to all engines.

### 4.15 Audit and analytics
Append-only audit events for scores, overrides, releases, reply decisions, sends and configuration changes. Analytics reads from replicas or summary tables so dashboard queries do not slow intake.

## 5. Request lifecycle and effective status

```mermaid
stateDiagram-v2
    [*] --> RECEIVED
    RECEIVED --> ANALYSING
    ANALYSING --> QUEUED_NORMAL: score 0 to 30
    ANALYSING --> IN_REVIEW: score 31 to 69
    ANALYSING --> HELD: score 70 to 100 or hard rule
    HELD --> IN_REVIEW: admin releases
    HELD --> CONFIRMED_SPAM: admin marks spam
    CONFIRMED_SPAM --> IN_REVIEW: admin restores
    QUEUED_NORMAL --> ASSIGNED
    IN_REVIEW --> ASSIGNED
    ASSIGNED --> IN_PROGRESS
    IN_PROGRESS --> RESOLVED
    RESOLVED --> CLOSED
    RESOLVED --> IN_PROGRESS: customer replies
    CLOSED --> [*]
```

**Effective colour rule:** the colour in force is the **latest valid admin override** if one exists, otherwise the **current assessment**. The original assessment and every override are stored separately and never edited. A new customer message creates a new assessment and may trigger a re-evaluation of the thread without losing history.

**Duplicate groups:** related requests share a canonical request. Surplus copies from the flood rule are marked `FLOOD_SURPLUS`, held, and displayed under the canonical request; they can be released individually.

## 6. Key sequences

### 6.1 Intake to classification

```mermaid
sequenceDiagram
    participant U as Customer
    participant API as Gateway and Intake
    participant DB as PostgreSQL
    participant W as Analysis worker
    participant S as Scoring engine
    participant P as Priority engine
    participant A as Auto-reply policy

    U->>API: Submit request (Idempotency-Key)
    API->>API: Authenticate, validate, rate-limit
    API->>DB: Store request and outbox event
    API-->>U: Reference number
    DB-->>W: RequestReceived event
    W->>W: Normalise, compute signals
    W->>S: Signals and config version
    S->>DB: Save assessment (score, colour, reasons)
    S->>P: Request context
    P->>DB: Save priority and SLA
    S->>A: Colour, intent, confidence
    A->>DB: Save reply decision
```

### 6.2 Smart auto-reply

```mermaid
sequenceDiagram
    participant A as Auto-reply policy
    participant K as Templates and knowledge
    participant L as Optional model
    participant G as Safety gate
    participant O as Outbound service
    participant H as Human agent
    participant C as Customer

    A->>A: Ordered rules (kill switch, loops, Red, sensitive, budget)
    alt Eligible and safe
        A->>K: Get approved template or article
        K-->>A: Content and version
        A->>L: Draft from retrieved content (optional)
        L-->>A: Draft or timeout, use template
        A->>G: Validate
        G-->>A: Pass
        A->>O: Send with idempotency key
        O-->>C: Reply
    else Needs approval
        A->>H: Draft for agent
        H->>G: Approve or edit
        G->>O: Send
        O-->>C: Reply
    else Red or sensitive
        A->>H: Hold or handoff, no detailed reply
    end
```

### 6.3 Admin override

```mermaid
sequenceDiagram
    participant Ad as Admin
    participant UI as Workbench
    participant API as API
    participant DB as Database

    Ad->>UI: Choose new colour and reason
    UI->>API: POST override
    API->>API: Check role, require reason
    API->>DB: Save override and audit event
    API-->>UI: Updated effective status
```

### 6.4 Flood handling

```mermaid
sequenceDiagram
    participant U as Customer
    participant R as Rate limiter
    participant W as Analysis worker
    participant DB as Database

    U->>R: Many near-identical submissions
    R->>R: Collapse retries by idempotency key
    W->>DB: Count near-identical in 60 minutes
    W->>DB: At the limit, mark surplus FLOOD_SURPLUS and hold
    W->>DB: Keep first request as canonical (Yellow)
    Note over W,DB: One acknowledgement per group, nothing deleted
```

## 7. Data architecture

### 7.1 Storage roles

| Store | Purpose |
|---|---|
| PostgreSQL | System of record: customers, requests, assessments, priorities, replies, actions, audit, configuration, outbox |
| Redis (when needed) | Rate-limit windows, counters, short-lived locks, idempotency locks |
| Object storage | Attachments with access control, malware scanning and retention |
| Search or vector index (later) | Large-scale similarity search |

### 7.2 Core tables (PostgreSQL)

```sql
CREATE TABLE customers (
  id            UUID PRIMARY KEY,
  external_ref  TEXT UNIQUE,
  display_name  TEXT NOT NULL,
  email_hash    CHAR(64),
  verified      BOOLEAN NOT NULL DEFAULT FALSE,
  trust_level   TEXT NOT NULL DEFAULT 'NEW'
                CHECK (trust_level IN ('NEW','KNOWN','TRUSTED','BLOCKED')),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE requests (
  id                   UUID PRIMARY KEY,
  public_ref           TEXT UNIQUE NOT NULL,
  customer_id          UUID REFERENCES customers(id),
  channel              TEXT NOT NULL,
  subject              TEXT,
  body                 TEXT NOT NULL,           -- original, unchanged
  body_normalized      TEXT NOT NULL,
  body_hash            CHAR(64) NOT NULL,       -- SHA-256 of normalized text
  intent               TEXT,
  intent_confidence    NUMERIC(4,3),
  lifecycle_status     TEXT NOT NULL,
  canonical_request_id UUID REFERENCES requests(id),
  is_flood_surplus     BOOLEAN NOT NULL DEFAULT FALSE,
  idempotency_key      TEXT,
  session_key_hash     CHAR(64),
  ip_key_hash          CHAR(64),
  created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (customer_id, idempotency_key)
);

CREATE TABLE risk_assessments (
  id                UUID PRIMARY KEY,
  request_id        UUID NOT NULL REFERENCES requests(id),
  score             SMALLINT NOT NULL CHECK (score BETWEEN 0 AND 100),
  colour            TEXT NOT NULL CHECK (colour IN ('GREEN','YELLOW','RED')),
  reason_codes      JSONB NOT NULL,
  signal_breakdown  JSONB NOT NULL,
  hard_rule         TEXT,
  scoring_version   TEXT NOT NULL,
  is_current        BOOLEAN NOT NULL DEFAULT TRUE,
  assessed_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE admin_actions (
  id           UUID PRIMARY KEY,
  request_id   UUID NOT NULL REFERENCES requests(id),
  admin_id     UUID NOT NULL,
  action       TEXT NOT NULL,        -- OVERRIDE, RELEASE, MARK_SPAM, RESTORE, ...
  old_value    TEXT,
  new_value    TEXT,
  reason       TEXT NOT NULL,        -- mandatory
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE priority_assessments (
  id            UUID PRIMARY KEY,
  request_id    UUID NOT NULL REFERENCES requests(id),
  priority_score SMALLINT NOT NULL,
  level         TEXT NOT NULL CHECK (level IN ('P1','P2','P3','P4')),
  sla_due_at    TIMESTAMPTZ,
  breakdown     JSONB NOT NULL,
  is_current    BOOLEAN NOT NULL DEFAULT TRUE,
  assessed_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE reply_decisions (
  id          UUID PRIMARY KEY,
  request_id  UUID NOT NULL REFERENCES requests(id),
  decision    TEXT NOT NULL,         -- AUTO_ACKNOWLEDGE, DRAFT_FOR_AGENT, ...
  reason      TEXT NOT NULL,
  template_id TEXT,
  template_version TEXT,
  decided_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE outbound_messages (
  id               UUID PRIMARY KEY,
  request_id       UUID NOT NULL REFERENCES requests(id),
  body             TEXT NOT NULL,
  template_id      TEXT,
  delivery_status  TEXT NOT NULL,    -- QUEUED, SENT, DELIVERED, FAILED, BOUNCED
  idempotency_key  TEXT NOT NULL UNIQUE,
  sent_at          TIMESTAMPTZ
);

CREATE TABLE audit_events (            -- append-only
  id          BIGSERIAL PRIMARY KEY,
  request_id  UUID,
  actor_type  TEXT NOT NULL,           -- SYSTEM, AGENT, ADMIN, CUSTOMER
  actor_id    TEXT,
  event_type  TEXT NOT NULL,
  metadata    JSONB,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE outbox (
  id            BIGSERIAL PRIMARY KEY,
  event_type    TEXT NOT NULL,
  payload       JSONB NOT NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  published_at  TIMESTAMPTZ
);

CREATE TABLE config_versions (
  version      TEXT PRIMARY KEY,
  config       JSONB NOT NULL,
  created_by   TEXT NOT NULL,
  approved_by  TEXT,
  is_active    BOOLEAN NOT NULL DEFAULT FALSE,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

Other tables: `request_signals`, `request_relations`, `reply_drafts`, `templates`, `blocklist`, `allowlist`.

**Effective colour view (concept):** for each request, take the latest row in `admin_actions` with `action = 'OVERRIDE'` that is still valid, otherwise the current row in `risk_assessments`.

### 7.3 Key indexes

```sql
CREATE INDEX ON requests (customer_id, created_at DESC);
CREATE INDEX ON requests (body_hash, created_at DESC);
CREATE INDEX ON requests (ip_key_hash, created_at DESC);
CREATE INDEX ON requests (canonical_request_id);
CREATE INDEX ON risk_assessments (request_id) WHERE is_current;
CREATE INDEX ON priority_assessments (level, sla_due_at) WHERE is_current;
CREATE INDEX ON audit_events (request_id, created_at);
CREATE INDEX ON outbox (published_at) WHERE published_at IS NULL;
```

### 7.4 Entity relationships

```mermaid
erDiagram
    CUSTOMER ||--o{ REQUEST : submits
    REQUEST ||--o{ RISK_ASSESSMENT : receives
    REQUEST ||--o{ PRIORITY_ASSESSMENT : has
    REQUEST ||--o{ REQUEST_SIGNAL : has
    REQUEST ||--o{ REPLY_DECISION : has
    REQUEST ||--o{ OUTBOUND_MESSAGE : has
    REQUEST ||--o{ REPLY_DRAFT : has
    REQUEST ||--o{ ADMIN_ACTION : records
    REQUEST ||--o{ AUDIT_EVENT : generates
    REQUEST ||--o{ REQUEST : canonical_of
```

### 7.5 Privacy and retention

- Store IP and session identifiers as **keyed hashes** (HMAC-SHA-256 with a rotating secret), not raw values, with a defined retention period.
- Keep only data needed for the purpose; restrict access to raw content and audit data by role.
- Define retention, export and deletion procedures per applicable policy; apply them to attachments and logs too.
- Redact personal data before sending anything to a language model (4.10, 11).

## 8. Algorithms

### 8.1 Rate limiting

- **Algorithm:** sliding-window log per key in Redis (a sorted set of request timestamps; remove entries older than the window; count; compare with the limit), executed atomically in one script. Burst and sustained windows use separate keys.
- **Key names (examples):** `rl:cust:{customer_id}:1m`, `rl:cust:{customer_id}:1h`, `rl:sess:{session_hash}:1m`, `rl:ip:{ip_hash}:1m`.
- **Defaults:** see Plan 4.3. Hard limit gives `429` with `Retry-After`; soft approach plus another risk signal triggers a challenge.
- **Fallback:** if Redis is unavailable, fall back to a coarse database-backed limit and log a degradation alert; intake stays available.

### 8.2 Normalisation and duplicate detection

**Normalisation (applied to a copy; the original is kept)**
1. Unicode normalisation (NFKC), lower-case, trim and collapse whitespace.
2. Remove quoted reply text, signatures and greetings.
3. Replace URLs with a placeholder and keep a list of extracted URLs.
4. Extract booking references, order numbers and dates into structured fields (configurable patterns) so they are compared separately.
5. Remove punctuation; keep digits that carry meaning.

**Matching**
- **Exact:** SHA-256 of the normalised text, looked up by customer within the window.
- **Near-duplicate:** word 3-gram shingles with Jaccard similarity, or TF-IDF cosine similarity; default threshold **0.85**. Optional sentence embeddings later.
- **Cross-customer copies:** compare hashes (and optionally MinHash) across customers in a 60-minute window.
- **Follow-up test:** a message with a new booking reference, a new attachment or at least 25 percent new content is a follow-up, not a duplicate.
- Similarity values are stored with `request_relations` so staff can see and unlink them.

### 8.3 Scoring

```text
inputs : signals (with confidence), customer trust level, config version
step 1 : evaluate hard rules H1 to H4
step 2 : for each group, group_points = min(cap, sum of applicable signal points)
         frequency/duplicate use the highest applicable value in their tables
step 3 : score = min(100, sum of group_points)
step 4 : if a hard rule fired, score = max(score, rule minimum)
step 5 : if trust_level is TRUSTED and no hard rule or flood rule, score = min(score, 69)
step 6 : colour = GREEN if score <= 30, YELLOW if score <= 69, else RED
output : score, colour, reason_codes, breakdown, hard_rule, scoring_version
```

The function has no randomness and no side effects, so replaying the same inputs with the same version gives the same result. Invariants (frequency plus duplicate at most 40; no single weak signal forces Red) are enforced by group caps and verified by property tests.

## 9. Events and queues

**Pattern:** transactional outbox. The request and its `RequestReceived` event are written in one transaction; a publisher moves outbox rows to the job queue. A database-backed queue is enough for the MVP; add a broker when volume requires.

| Event | Producer | Consumers | Key fields |
|---|---|---|---|
| `RequestReceived` | Intake | Analysis worker | request_id, customer_id, channel, created_at |
| `AssessmentCompleted` | Scoring | Classification, Priority, Auto-reply | request_id, score, colour, reason_codes, version |
| `PriorityComputed` | Priority engine | Workbench, alerts | request_id, level, sla_due_at |
| `ReplyDecided` | Auto-reply policy | Composer, Workbench | request_id, decision, reason |
| `ReplySent` | Outbound | Audit, analytics | request_id, message_id, status |
| `AdminActionApplied` | API | Audit, analytics, scoring feedback | request_id, action, reason |
| `ConfigPublished` | Config service | All engines | version, approved_by |

**Delivery rules:** at-least-once delivery with idempotent consumers keyed by `(event_id, consumer)`; bounded retries with exponential backoff; a dead-letter list with alerts; no event handler may send a customer message without the outbound idempotency key.

## 10. API specification

All endpoints are under `/api/v1`, use HTTPS, JSON, pagination and correlation IDs.

| Method | Path | Purpose | Access |
|---|---|---|---|
| POST | `/requests` | Submit a request | Customer or channel |
| GET | `/requests` | List and filter | Agent, Lead, Admin |
| GET | `/requests/{id}` | Detail and history | Authorised user |
| GET | `/requests/{id}/assessment` | Score, reasons, breakdown | Agent, Lead, Admin |
| POST | `/requests/{id}/reassess` | Re-run scoring | Agent, Lead, Admin |
| POST | `/requests/{id}/override` | Override colour | Admin |
| POST | `/requests/{id}/release` | Release a held request | Admin |
| POST | `/requests/{id}/mark-spam` | Mark as spam | Admin |
| POST | `/requests/{id}/restore` | Restore from spam | Admin |
| POST | `/requests/{id}/links` | Link or merge duplicates | Agent, Lead, Admin |
| POST | `/requests/{id}/reply-drafts` | Create a draft | Agent or permitted automation |
| POST | `/requests/{id}/replies` | Send an approved reply | Agent or permitted automation |
| GET / PUT | `/admin/automation-settings` | Auto-reply settings and kill switch | Admin |
| GET / POST | `/admin/config` | View and publish configuration | Admin (maker-checker) |
| GET | `/analytics/overview` | Metrics | Lead, Admin |

**Create request**

```http
POST /api/v1/requests
Idempotency-Key: 7c1f0e3a-...
Content-Type: application/json

{ "channel": "web", "subject": "Booking not confirmed",
  "body": "I paid but have no confirmation.", "client_token": "..." }
```
```json
{ "request_id": "9a2b...", "reference": "REQ-12345", "status": "RECEIVED" }
```

**List requests (example query):** `GET /requests?colour=YELLOW&priority=P1,P2&sort=priority_desc&limit=50&cursor=...`

```json
{
  "items": [{
    "id": "9a2b...", "reference": "REQ-12345",
    "customer": {"id": "c-77", "name": "A. Rahman"},
    "preview": "I paid but have no confirmation...",
    "submitted_at": "2026-11-14T16:00:00Z",
    "submission_count": 3,
    "risk": {"score": 31, "colour": "YELLOW", "effective_colour": "YELLOW",
             "reason_codes": ["BURST_SUBMISSIONS", "NEAR_DUPLICATE"],
             "scoring_version": "rules-v1"},
    "priority": {"level": "P2", "score": 58, "sla_due_at": "2026-11-14T20:00:00Z"},
    "auto_reply": "SENT"
  }],
  "next_cursor": "..."
}
```

**Override**

```json
POST /requests/9a2b.../override
{ "new_colour": "GREEN", "reason_code": "VERIFIED_GENUINE", "note": "Customer confirmed by phone" }
```
Rejects with `422` if the reason is missing and `403` for non-admins.

**Error format:** `{ "error": { "code": "RATE_LIMITED", "message": "Please try again shortly.", "retry_after_seconds": 30, "correlation_id": "..." } }`

**Access control summary**

| Action | Customer | Agent | Lead | Admin | System |
|---|---|---|---|---|---|
| Create own request | Yes | No | No | No | Yes |
| Read own request | Yes | n/a | n/a | n/a | n/a |
| Read queues and assessments | No | Yes | Yes | Yes | Yes |
| Override, release, mark spam, blocklist | No | No | No | Yes | No |
| Send reply | No | Yes | Yes | Yes | Gated automation |
| Change automation or configuration | No | No | No | Yes | No |
| View audit trail | No | Limited | Yes | Yes | No |

Ordinary customers never see scoring rules, reason codes or private signals.

## 11. Security, privacy and threat model

| Threat | Example | Control |
|---|---|---|
| Spoofed sender | Forged email causing replies to a third party | Verify senders; no replies to unverified Red senders; no detailed replies |
| Prompt injection | Request text tells the model to reveal data or promise a refund | Treat text as data; model has no tools or secrets; structured output; safety gate; test T23 |
| Information disclosure | One customer reads another's request | Object-level authorisation on every ID; test T25 |
| Data leakage to a model | Personal data sent to an external service | Redaction and minimisation; provider abstraction; log what is sent |
| Denial of service | Flood of requests or huge payloads | Rate limits, size limits, queue backpressure, flood rule |
| Rate-limit bypass | Rotating IPs or sessions | Account-first keys, coordinated-burst signal, challenges |
| Cross-site scripting | Malicious HTML in a request shown to staff | Escape or sanitise all output; content-security policy |
| Injection | SQL or command injection through fields | Parameterised queries, strict validation |
| Server-side request risks | URL inspection fetching internal addresses | Use reputation lookups, or fetch only through a sandbox with an allowlist |
| Malicious attachments | Malware upload | Type and size limits, scanning, isolated storage |
| Regex abuse | Pattern causing excessive processing | Safe patterns, timeouts |
| Tampering and repudiation | Edited logs, denied actions | Append-only audit, restricted write access, actor IDs |
| Privilege misuse | Agent overriding or editing configuration | Role checks, maker-checker for configuration, audit |

Additional controls: HTTPS everywhere, secrets in a secret manager, least-privilege database roles, encrypted backups, dependency scanning, and a reviewed retention policy.

## 12. Reliability, degradation and scaling

**Degradation behaviour**

| Failure | Behaviour |
|---|---|
| Language model down or slow | Use templates; skip AI drafting; intake and scoring unaffected |
| Redis down | Fall back to coarse database limits; alert |
| Threat-intelligence or URL service down | Skip reputation signals, keep rules, mark signal as unavailable |
| Email provider down | Queue outbound messages; retry with limits; show delivery state |
| Analysis worker down | Requests stay stored with status `RECEIVED`; queue depth alert; retry on recovery |
| Database slow | Shed non-critical dashboard queries; protect intake writes |

**Reliability patterns:** transactional outbox, idempotent consumers and sends, bounded retries with a dead-letter list, timeouts and circuit breakers on external calls, backups with tested restores.

**Scale-up path:** separate analysis and outbound workers and scale by queue depth; introduce a message broker; add a search or vector index for similarity; partition or archive old requests and events; add read replicas or an analytics store.

## 13. Observability

| Area | Metrics |
|---|---|
| Intake | Requests per minute, acknowledgement latency, validation failures, `429` count |
| Pipeline | Queue depth and age, analysis latency, worker errors, dead-letter size |
| Classification | Share of Green, Yellow and Red; override rate; flood rule activations |
| Quality | False positives and false negatives from review samples; precision and recall |
| Priority | SLA breaches by level, urgent-review count |
| Held queue | Count and oldest age versus the review SLA |
| Auto-reply | Decisions by type, sends, failures, bounces, edit and reject rate, loop-protection hits |
| Dependencies | Model, Redis, email provider and threat-intelligence latency and errors |

**Alerts:** queue age above a limit, Red share more than double the baseline, held item near or past its SLA, auto-reply failure spike, delivery bounce spike, dead-letter growth, scoring errors.

**Logging and tracing:** structured logs with the correlation ID, no raw personal data in logs, a trace from intake through scoring to reply.

## 14. Deployment and configuration

- **Environments:** development, staging (with synthetic and golden data) and production, deployed from the same container image.
- **Packaging:** Docker; one application image with separate worker processes; database migrations versioned and reversible.
- **Configuration:** scoring, limits, priority and auto-reply settings live in `config_versions`, validated on publish (caps sum to 100, thresholds do not overlap, points within caps), approved by a second person, and rollbackable. Secrets are never stored in configuration.
- **Feature flags:** per auto-reply stage, channel and intent; a global kill switch.
- **CI/CD:** run unit, property, integration and security checks, plus the golden-dataset regression before every release.
- **Backups and recovery:** regular encrypted backups, restore drills, documented recovery objectives.

## 15. Technology choices

Pick what matches the team's skills; this is one practical option.

| Layer | Suggested option | Alternative |
|---|---|---|
| Frontend | React with TypeScript | Any component framework |
| Backend API | FastAPI (Python) | Node.js with Express or NestJS |
| Database | PostgreSQL | Any relational database with transactions |
| Cache and limits | Redis | Database-backed limits for very small scale |
| Background jobs | Celery or RQ | BullMQ, or a database-backed queue |
| Text similarity | Shingles with Jaccard, or TF-IDF cosine | Sentence embeddings later |
| Intent and spam | Rules first, then a validated classifier | Hosted classification service |
| Reply drafting | Language model behind a provider abstraction, optional | Templates only |
| Attachments | S3-compatible storage with scanning | Local encrypted storage (development only) |
| Deployment | Docker on a managed platform or cloud VM | Kubernetes at larger scale |
| Monitoring | Structured logs, metrics, tracing, error tracking | Managed observability suite |

Do not add microservices, vector databases or multiple AI models before the MVP needs them. Check that every library and model licence allows your intended use.

## 16. Architecture decisions

| # | Decision | Choice | Reason |
|---|---|---|---|
| D1 | Structure | Modular monolith plus workers | Faster to build and debug; clear module boundaries for later splits |
| D2 | Scoring | Deterministic, explainable rules with capped groups | Testable, auditable, no labelled data needed at the start |
| D3 | Repetition handling | Caps keep repetition at 40 points; flood rule holds only surplus | Honors "multiple submissions are not spam" while handling floods |
| D4 | Red handling | Hold, never delete | Avoids losing genuine requests |
| D5 | Risk vs priority | Separate scores and queues | Urgent genuine work is not hidden by risk |
| D6 | Overrides | Stored separately; effective status derived | Preserves audit integrity |
| D7 | Auto-reply | Templates first, staged rollout, safety gate | Safer than unrestricted generation |
| D8 | Reliability | Transactional outbox and idempotency everywhere | No lost events, no duplicate replies |
| D9 | Configuration | Versioned, validated, maker-checker | Prevents unsafe changes |
| D10 | Network identifiers | Keyed hashes with retention | Privacy and shared-IP fairness |
| D11 | AI optionality | System works without the model | AI failure must not block intake |

## 17. Architecture acceptance checklist

- [ ] A request is stored before receipt is confirmed.
- [ ] Intake works when AI, Redis or email providers are down.
- [ ] Each assessment stores score, colour, reason codes, breakdown and version.
- [ ] Repetition alone cannot produce Red (frequency plus duplicate at most 40).
- [ ] Flood handling holds only surplus copies; the canonical request stays visible.
- [ ] Priority and risk are separate fields and separate decisions.
- [ ] Red requests are held, recoverable and visible to admins, with age alerts.
- [ ] Overrides need authorisation and a reason; originals are preserved.
- [ ] Auto-reply uses approved sources and passes the safety gate; loops and back-scatter are prevented.
- [ ] Sensitive or uncertain requests go to humans.
- [ ] Outbound sends and event handlers are idempotent and delivery-tracked.
- [ ] Object-level authorisation protects customer data.
- [ ] Configuration is validated, versioned, approved and rollbackable.
- [ ] Every significant action is audited.
- [ ] Queue, error, quality and reply metrics are observable with alerts.

## 18. Open questions

1. Which channels launch first, and what email headers can we rely on?
2. Is identity verified, anonymous or mixed, and how is trust level assigned?
3. Which categories are sensitive, and who approves templates and knowledge articles?
4. What are the SLA targets by priority and the expected request volume?
5. Which languages and time zones must be supported?
6. What are the retention periods and regional data rules?
7. Is this embedded in an existing helpdesk or standalone?
8. Which language-model provider, if any, and what data may be sent to it?

**Final architecture recommendation:** start with a modular monolith, PostgreSQL and background workers, adding Redis where limits need it. Keep scoring explainable and deterministic, keep priority separate, and roll out auto-reply in stages behind a safety gate and a kill switch.

**Key rule:** classify risk, prioritize service, and automate replies as three related but independent decisions.
