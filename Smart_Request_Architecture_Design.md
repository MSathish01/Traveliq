# Smart Request Classification, Prioritization & Auto-Reply System

## Architecture Design

**Architecture style:** Modular monolith for the initial MVP, with
asynchronous workers and clear service boundaries. This keeps the first
implementation manageable while allowing high-volume components to be
separated later.

------------------------------------------------------------------------

## 1. Architecture Goals

-   Process high volumes of customer submissions reliably.
-   Separate spam risk from business priority.
-   Make classification explainable and configurable.
-   Protect genuine customers from false-positive spam decisions.
-   Send safe, useful auto-replies without hallucinated promises.
-   Keep human review and administrator override available.
-   Maintain audit history, privacy, and secure access.
-   Support later scaling through queues, caching, and independently
    scalable workers.

------------------------------------------------------------------------

## 2. High-Level Architecture

``` mermaid
flowchart TD
    C[Customer / Requester] --> CH[Web / Mobile / Email / API Channel]
    CH --> GW[API Gateway]
    GW --> AUTH[Authentication & Request Validation]
    AUTH --> RL[Rate Limiter]
    RL --> IN[Intake Service]
    IN --> DB[(Request Database)]
    IN --> Q[Processing Queue]

    Q --> DUP[Duplicate & Frequency Analyzer]
    Q --> CNT[Content / Spam Analyzer]
    Q --> BEH[Behaviour Analyzer]

    DUP --> SCORE[Risk Scoring Engine]
    CNT --> SCORE
    BEH --> SCORE
    SCORE --> DEC[Classification Decision]
    DEC --> DB

    DEC --> PRI[Priority & SLA Engine]
    PRI --> DB
    DEC --> AUTO[Auto-Reply Policy Engine]

    AUTO --> KB[Approved Templates / Knowledge Base]
    AUTO --> SAFE[Reply Safety & Eligibility Checks]
    SAFE -->|Eligible| OUT[Outbound Message Service]
    SAFE -->|Needs approval| DRAFT[Agent Draft Queue]
    SAFE -->|Held| HOLD[Admin Review Queue]

    OUT --> CH
    DRAFT --> UI[Agent / Admin Dashboard]
    HOLD --> UI
    DB --> UI
    UI --> ACT[Agent / Admin Actions]
    ACT --> DB
    ACT --> AUD[Audit Log]

    DB --> ANA[Analytics & Monitoring]
    AUD --> ANA
```

### Flow summary

1.  A customer submits a request through a supported channel.
2.  The API validates the request, authenticates the user where
    applicable, and applies rate limits.
3.  The intake service stores the original request and publishes a
    processing event.
4.  Analysis workers calculate duplicate, frequency, content, and
    behaviour signals.
5.  The scoring engine creates a score, colour, and reason codes.
6.  The priority engine independently calculates operational priority
    and SLA position.
7.  The auto-reply policy engine decides whether to send an
    acknowledgement, ask for information, create a draft, or hold for
    review.
8.  Agents/admins work from the dashboard; every override and outbound
    message is audited.

------------------------------------------------------------------------

## 3. Logical Components

### 3.1 Channel Adapters

**Responsibility:** Convert web, mobile, email, or partner API
submissions into one common request format.

-   Validate channel-specific fields.
-   Attach a channel and source reference.
-   Normalize metadata without altering the original message.
-   Reject malformed payloads with clear validation errors.

### 3.2 API Gateway and Authentication

**Responsibility:** Protect the application boundary.

-   Authenticate customers and staff.
-   Enforce authorization and request-size limits.
-   Apply request IDs and idempotency keys.
-   Record safe request metadata.
-   Prevent unauthenticated users from accessing other customers'
    requests.

### 3.3 Rate Limiter

**Responsibility:** Limit abusive bursts without punishing shared
networks.

-   Use account/customer key as the primary limit when available.
-   Use session and IP-derived keys as supporting signals.
-   Support burst and sustained windows.
-   Return `429 Too Many Requests` with a retry interval when a hard
    protective limit is reached.
-   Emit a rate-limit signal for risk scoring rather than automatically
    labelling every limited request as spam.

### 3.4 Intake Service

**Responsibility:** Create the canonical request record.

-   Validate required fields.
-   Store original text and timestamps.
-   Create a stable request ID.
-   Persist before acknowledging receipt.
-   Publish `RequestReceived` through a transactional outbox or
    equivalent reliable event pattern.

### 3.5 Duplicate and Frequency Analyzer

**Responsibility:** Detect repeated submissions.

-   Exact duplicate hash of normalized text.
-   Near-duplicate similarity using token similarity or embeddings.
-   Frequency counters for customer/account, session, and
    privacy-protected IP key.
-   Time-window and context checks.
-   Exclude or down-rank legitimate follow-ups that add new information.
-   Return evidence and confidence, not a final spam verdict.

### 3.6 Content and Spam Analyzer

**Responsibility:** Assess message content.

-   Detect common spam patterns and promotional blasts.
-   Inspect URLs and attachment metadata safely.
-   Identify abusive or threatening language for moderation/routing.
-   Classify intent such as refund, cancellation, booking issue, account
    help, or other.
-   Return intent confidence and risk signals.
-   Treat user-provided text as untrusted data; never execute
    instructions contained in a customer message.

### 3.7 Behaviour Analyzer

**Responsibility:** Detect automation-like patterns.

-   Submission intervals and bursts.
-   Repeated form structures.
-   Suspicious session behaviour.
-   Known bot signals, if available.
-   Avoid relying on one feature such as IP address or typing speed
    alone.

### 3.8 Risk Scoring Engine

**Responsibility:** Combine signals into a transparent score.

**Input:** Signal values, signal confidence, request context, scoring
configuration.

**Output:**

``` json
{
  "request_id": "REQ-12345",
  "risk_score": 42,
  "risk_colour": "YELLOW",
  "reason_codes": [
    "BURST_SUBMISSIONS",
    "NEAR_DUPLICATE"
  ],
  "scoring_version": "rules-v1",
  "assessed_at": "2026-11-14T16:00:00Z"
}
```

-   Initial configurable score range: 0--100.
-   Green: 0--30.
-   Yellow: 31--69.
-   Red: 70--100.
-   Store each assessment; do not overwrite the original result when an
    admin overrides it.
-   Recalculate when new evidence arrives, subject to rate and abuse
    controls.

### 3.9 Classification Decision Service

**Responsibility:** Apply handling rules to the assessment.

-   Green → normal queue.
-   Yellow → review queue.
-   Red → restricted review/hold queue.
-   Never permanently delete a request based only on automated
    classification.
-   Allow admin release, override, or spam marking with a reason.

### 3.10 Priority and SLA Engine

**Responsibility:** Determine which genuine request should be handled
first.

Keep priority separate from risk. For example, a low-risk urgent request
may be more important than a high-risk request held for investigation.

Possible priority inputs: - Business impact and request severity. - SLA
deadline and elapsed time. - Time-sensitive booking or service context,
when available. - Customer impact and request age. - Team availability
and routing rules.

Output may include `priority_level`, `priority_score`, `sla_due_at`, and
`priority_reasons`.

### 3.11 Smart Auto-Reply Policy Engine

**Responsibility:** Select the safest next response.

Inputs: - Risk colour and reason codes. - Detected intent and
confidence. - Required fields and missing information. - Approved
knowledge availability. - Sensitive-topic flags. - Customer preference
for human support. - Previous automated replies in the conversation.

Decision outputs: - `AUTO_ACKNOWLEDGE` - `AUTO_ASK_CLARIFICATION` -
`DRAFT_FOR_AGENT` - `HUMAN_HANDOFF` - `HOLD_FOR_ADMIN` - `NO_REPLY`

### 3.12 Reply Composer and Knowledge Retrieval

**Responsibility:** Create a response grounded in approved information.

-   Retrieve versioned templates and approved knowledge articles.
-   Fill placeholders only from validated request data.
-   Optionally use an LLM to summarize or draft from retrieved content.
-   Require source references for policy-based answers.
-   Avoid unsupported claims, guarantees, or claims that an action is
    complete.
-   Use a deterministic template fallback if the AI service is
    unavailable.

### 3.13 Reply Safety Gate

**Responsibility:** Validate a proposed reply before sending.

Checks: - Is the request eligible for automation? - Is the answer
supported by an approved source? - Does it disclose personal or account
information? - Does it promise a refund, cancellation, booking change,
or other action without a successful transaction result? - Is the
request in a sensitive category? - Is the message a duplicate of an
earlier auto-reply? - Is the recipient correct? - Is the reply likely to
create an automated loop?

Only replies that pass every required check can be sent automatically.
Otherwise create a draft or hand off to a human.

### 3.14 Outbound Message Service

**Responsibility:** Deliver and track customer-facing responses.

-   Send through the original supported channel.
-   Use idempotency keys to prevent duplicate sends.
-   Record queued, sent, delivered, failed, or bounced status.
-   Retry transient errors safely.
-   Do not retry permanent failures indefinitely.
-   Ignore system-generated messages during inbound request analysis
    where appropriate.

### 3.15 Agent and Admin Dashboard

**Responsibility:** Provide operational control.

**Agent view** - Assigned and team queues. - Request detail,
conversation, duplicate links, priority, SLA. - Risk score with
human-readable reasons. - Auto-reply draft and approved knowledge
references. - Reply, assign, escalate, link, and request-human actions.

**Admin view** - All queues, including restricted Red review. -
Override, release, mark spam, restore, and configure thresholds. -
Manage templates, allowed intents, and automation settings. - Review
audit history and false-positive reports.

Show status text as well as colours; do not use colour as the only
indicator.

### 3.16 Audit, Analytics, and Monitoring

**Responsibility:** Make the system measurable and accountable.

-   Record score, colour, reasons, rule/model version, and time.
-   Record admin overrides and reasons.
-   Record auto-reply content, source/template version, approval, and
    delivery status.
-   Monitor processing latency, queue depth, failures, false positives,
    and auto-reply performance.
-   Restrict access to audit data.

------------------------------------------------------------------------

## 4. Detailed Processing Sequences

### 4.1 Incoming request classification

``` mermaid
sequenceDiagram
    participant U as Customer
    participant API as API / Intake
    participant DB as Database
    participant W as Analysis Workers
    participant R as Risk Engine
    participant P as Priority Engine
    participant A as Auto-Reply Policy
    participant UI as Agent Dashboard

    U->>API: Submit request
    API->>API: Validate, authenticate, rate-limit
    API->>DB: Store original request
    API-->>U: Return request reference
    API->>W: Publish RequestReceived
    W->>W: Check duplicates, frequency, content, behaviour
    W->>R: Send risk signals
    R->>R: Calculate score, colour, reason codes
    R->>DB: Save assessment
    R->>P: Send request context
    P->>DB: Save priority and SLA
    R->>A: Send risk, intent, confidence
    A->>A: Evaluate auto-reply policy
    A->>DB: Save action or draft
    DB-->>UI: Display request and status
```

### 4.2 Smart auto-reply

``` mermaid
sequenceDiagram
    participant A as Auto-Reply Policy
    participant K as Approved Knowledge / Templates
    participant L as Optional AI Drafter
    participant S as Safety Gate
    participant O as Outbound Service
    participant H as Human Agent
    participant C as Customer

    A->>A: Check risk, intent, confidence, sensitivity
    alt Eligible low-risk known request
        A->>K: Retrieve approved answer/template
        K-->>A: Return source and template
        A->>L: Draft response (optional)
        L-->>A: Return grounded draft
        A->>S: Validate response
        S-->>A: Pass
        A->>O: Send with idempotency key
        O-->>C: Deliver reply
    else Needs human approval
        A->>H: Create draft / handoff
        H->>S: Review and approve
        S->>O: Send approved response
        O-->>C: Deliver reply
    else Red / suspected spam
        A->>H: Hold for admin review
    end
```

### 4.3 Admin override

``` mermaid
sequenceDiagram
    participant Admin
    participant UI as Dashboard
    participant API
    participant DB

    Admin->>UI: Override classification
    UI->>API: Submit new status + reason
    API->>API: Verify admin permission
    API->>DB: Save override and audit event
    API-->>UI: Return updated effective status
```

------------------------------------------------------------------------

## 5. Data Architecture

### Recommended logical storage

-   **Relational database (e.g., PostgreSQL):** customers, requests,
    assessments, relations, replies, admin actions, audit records.
-   **Cache / rate-limit store (e.g., Redis):** counters, cooldowns,
    idempotency locks, short-lived deduplication data.
-   **Object storage:** attachments, with access controls, malware
    scanning, and retention policies.
-   **Search index (optional):** request text search and similarity
    lookup at larger scale.
-   **Message broker (optional for MVP):** background processing and
    outbound events. A database-backed job queue may be enough
    initially.

### Entity relationship overview

``` mermaid
erDiagram
    CUSTOMER ||--o{ REQUEST : submits
    REQUEST ||--o{ RISK_ASSESSMENT : receives
    REQUEST ||--o{ REQUEST_SIGNAL : has
    REQUEST ||--o{ OUTBOUND_MESSAGE : has
    REQUEST ||--o{ REPLY_DRAFT : has
    REQUEST ||--o{ ADMIN_ACTION : records
    REQUEST ||--o{ AUDIT_EVENT : generates
    REQUEST ||--o{ REQUEST_RELATION : source
    REQUEST ||--o{ REQUEST_RELATION : related
    CUSTOMER {
      string id PK
      string display_name
      string account_id
    }
    REQUEST {
      string id PK
      string customer_id FK
      string channel
      string subject
      text body
      datetime created_at
      string status
      string priority
    }
    RISK_ASSESSMENT {
      string id PK
      string request_id FK
      int score
      string colour
      json reason_codes
      string scoring_version
      datetime assessed_at
    }
    REQUEST_SIGNAL {
      string id PK
      string request_id FK
      string signal_type
      float signal_value
      datetime observed_at
    }
    OUTBOUND_MESSAGE {
      string id PK
      string request_id FK
      text body
      string delivery_status
      string idempotency_key
    }
    REPLY_DRAFT {
      string id PK
      string request_id FK
      text body
      string source_version
      string status
    }
    ADMIN_ACTION {
      string id PK
      string request_id FK
      string admin_id
      string action
      string reason
      datetime created_at
    }
    AUDIT_EVENT {
      string id PK
      string request_id FK
      string event_type
      json metadata
      datetime created_at
    }
    REQUEST_RELATION {
      string id PK
      string source_request_id
      string related_request_id
      string relation_type
      float similarity
    }
```

------------------------------------------------------------------------

## 6. API Design

  --------------------------------------------------------------------------------------------
  Method            Endpoint                               Purpose           Access
  ----------------- -------------------------------------- ----------------- -----------------
  POST              `/api/v1/requests`                     Submit a request  Customer /
                                                                             channel

  GET               `/api/v1/requests`                     List/filter       Agent / Admin
                                                           requests          

  GET               `/api/v1/requests/{id}`                View request and  Authorized user
                                                           history           

  GET               `/api/v1/requests/{id}/assessment`     View score and    Agent / Admin
                                                           reasons           

  POST              `/api/v1/requests/{id}/reassess`       Re-run assessment Agent / Admin

  POST              `/api/v1/requests/{id}/override`       Override          Admin
                                                           classification    

  POST              `/api/v1/requests/{id}/release`        Release held      Admin
                                                           request           

  POST              `/api/v1/requests/{id}/reply-drafts`   Generate reply    Agent / permitted
                                                           draft             automation

  POST              `/api/v1/requests/{id}/replies`        Send approved     Agent / permitted
                                                           reply             automation

  GET               `/api/v1/analytics/overview`           Operational       Lead / Admin
                                                           metrics           

  GET/PUT           `/api/v1/admin/automation-settings`    Read/update       Admin
                                                           auto-reply        
                                                           settings          
  --------------------------------------------------------------------------------------------

### API requirements

-   Validate payloads server-side.
-   Paginate list responses.
-   Apply object-level authorization to every request ID.
-   Require a reason for admin overrides and spam actions.
-   Use idempotency keys for request creation and outbound sends.
-   Return stable error codes and correlation IDs.
-   Never expose internal risk rules or private signals to ordinary
    customers.

------------------------------------------------------------------------

## 7. Security, Privacy, and Abuse Controls

-   Role-based access: customer, agent, team lead, administrator.
-   Enforce customer ownership on every read and write.
-   Encrypt traffic with HTTPS and protect stored secrets.
-   Hash or minimize IP-derived identifiers; set a retention period.
-   Store only necessary behavioural data.
-   Scan uploaded files and restrict file types and sizes.
-   Sanitize output to prevent cross-site scripting.
-   Protect against SQL injection and insecure direct object references.
-   Keep customer content separate from system instructions; do not
    execute instructions in request text.
-   Keep audit logs tamper-resistant and access-controlled.
-   Provide retention, export, and deletion workflows consistent with
    applicable policy and law.

------------------------------------------------------------------------

## 8. Reliability and Scalability

### MVP deployment

A modular monolith can host: - API and intake. - Request and admin
services. - Classification and priority modules. - Auto-reply policy. -
Dashboard backend.

Run analysis and outbound delivery as background workers. Use PostgreSQL
as the system of record and Redis for rate limits and short-lived locks
if required.

### Scale-up path

When traffic grows: 1. Separate analysis workers and autoscale by queue
depth. 2. Separate outbound messaging workers. 3. Introduce a message
broker if the database job queue is no longer sufficient. 4. Add a
search/vector index for large-scale semantic duplicate detection. 5.
Partition/archive old request and event data according to retention
policy. 6. Add read replicas or analytics storage if dashboard queries
affect transactional performance.

### Reliability patterns

-   Transactional outbox for reliable event publication.
-   Idempotent consumers and outbound sends.
-   Bounded retries with dead-letter handling.
-   Timeouts and circuit breakers for AI/knowledge services.
-   Deterministic template fallback if AI is unavailable.
-   Backups and tested restore procedures.

------------------------------------------------------------------------

## 9. Suggested Technology Stack

Choose based on the team's existing skills and infrastructure; the
following is one practical option, not a mandatory requirement.

  -----------------------------------------------------------------------
  Layer                               Suggested option
  ----------------------------------- -----------------------------------
  Frontend                            React + TypeScript

  Backend API                         FastAPI (Python) or Node.js/Express

  Database                            PostgreSQL

  Cache / rate limits                 Redis

  Background jobs                     Celery/RQ (Python) or BullMQ
                                      (Node.js)

  Text similarity                     TF-IDF/cosine or sentence
                                      embeddings; start simple

  Intent / spam model                 Rules first; later a validated ML
                                      classifier

  AI drafting                         LLM behind a provider abstraction,
                                      with approved knowledge retrieval

  Attachments                         S3-compatible object storage

  Deployment                          Docker; managed platform or cloud
                                      VM

  Monitoring                          Structured logs, metrics, tracing,
                                      error tracking
  -----------------------------------------------------------------------

Do not introduce microservices, vector databases, or multiple AI models
before the MVP requires them.

------------------------------------------------------------------------

## 10. Non-Functional Requirements

-   **Performance:** Fast request acknowledgement; expensive analysis
    runs asynchronously.
-   **Availability:** Intake should remain usable if AI services are
    down.
-   **Consistency:** Persist a request before confirming receipt.
-   **Security:** Object-level authorization and role checks on every
    sensitive action.
-   **Explainability:** Score, colour, and reason codes visible to
    authorized staff.
-   **Accessibility:** Status labels must not rely on colour alone.
-   **Maintainability:** Version scoring rules, templates, prompts, and
    knowledge articles.
-   **Observability:** Track queue depth, worker errors, response
    latency, and delivery outcomes.

------------------------------------------------------------------------

## 11. Architecture Decisions and Trade-offs

  -----------------------------------------------------------------------
  Decision                MVP choice              Reason
  ----------------------- ----------------------- -----------------------
  Application structure   Modular monolith        Faster to build and
                                                  debug

  Classification          Explainable rules first No labelled dataset
                                                  required at the start

  AI use                  Optional intent/draft   AI failure must not
                          assistance              block request intake

  Duplicate matching      Exact hash + basic      Lower cost and easier
                          similarity              evaluation

  Processing              Background jobs         Keeps customer
                                                  submission responsive

  Red handling            Hold for admin          Avoids losing genuine
                                                  customer requests

  Auto-reply              Approved templates      Safer than unrestricted
                          first                   generation

  Storage                 PostgreSQL              Strong transactional
                                                  consistency and
                                                  auditability
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 12. Architecture Acceptance Checklist

-   [ ] A request is stored before receipt is confirmed.
-   [ ] Intake works even when AI services are unavailable.
-   [ ] Risk assessment stores score, colour, reason codes, and version.
-   [ ] Repeated legitimate submissions are not automatically treated as
    spam.
-   [ ] Priority and risk are separate fields and separate decisions.
-   [ ] Red requests are held, recoverable, and visible to admins.
-   [ ] Admin override requires authorization and a reason.
-   [ ] Auto-reply uses approved sources and passes safety checks.
-   [ ] Sensitive or uncertain requests are handed to humans.
-   [ ] Outbound messages are idempotent and delivery-tracked.
-   [ ] Customer data is protected by object-level authorization.
-   [ ] All significant actions are auditable.
-   [ ] Queue, error, false-positive, and reply metrics are observable.

------------------------------------------------------------------------

## 13. Final Architecture Recommendation

Start with a **modular monolith + PostgreSQL + background workers**,
adding Redis only where rate limiting and short-lived coordination need
it. Use explainable rules for risk scoring, exact/near-duplicate checks,
and a separate priority engine. Add Smart Auto-Reply in stages: approved
acknowledgements first, clarification templates next, and AI-assisted
answers only when confidence, source grounding, and safety checks are
proven.

The key system rule is:

**Classify risk, prioritize service, and automate replies as three
related but independent decisions.**
