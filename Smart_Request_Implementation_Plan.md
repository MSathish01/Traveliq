# Smart Request Classification, Prioritization & Auto-Reply System

## Implementation Plan

**Document purpose:** Define a practical, phased implementation plan for
an intelligent request-management agent that classifies incoming
customer submissions, detects spam and abuse, prioritizes genuine
requests, and sends safe, context-aware automatic replies.

------------------------------------------------------------------------

## 1. Executive Summary

Build an agent that receives customer requests, evaluates their content
and behaviour, assigns a risk score from 0--100, classifies them as
Green, Yellow, or Red, and places them in a prioritized work queue. Add
a Smart Auto-Reply System that acknowledges genuine requests, asks for
missing information, provides approved answers to common questions, and
routes uncertain or sensitive cases to a human.

The system must **not equate repeated submissions with spam**. It should
combine several signals---frequency, content similarity, account/IP
patterns, content risk, and prior behaviour---and explain why a request
received its score. Red requests should be held for review, not silently
deleted.

### Core outcomes

-   Reduce manual sorting and repetitive acknowledgement work.
-   Surface urgent, genuine customer requests.
-   Detect likely spam while minimizing false positives.
-   Provide consistent, approved first responses.
-   Preserve administrator control, auditability, and customer access to
    appeal or correct mistakes.

------------------------------------------------------------------------

## 2. Scope and Functional Modules

1.  **Request Intake:** Accept requests from the supported channels and
    validate the payload.
2.  **Identity & Session Context:** Resolve customer/account identifiers
    and capture privacy-conscious network signals.
3.  **Duplicate & Frequency Analysis:** Detect exact duplicates,
    near-duplicates, bursts, and repeated follow-ups.
4.  **Content & Behaviour Analysis:** Identify spam indicators, abusive
    content, suspicious links, and automation patterns.
5.  **Risk Scoring:** Calculate a transparent 0--100 risk score with
    reason codes.
6.  **Colour Classification:** Apply Green, Yellow, or Red thresholds.
7.  **Priority Engine:** Rank genuine requests using business urgency,
    customer impact, age, and SLA---not risk score alone.
8.  **Smart Auto-Reply:** Choose an approved response action based on
    intent, confidence, risk, and missing information.
9.  **Agent/Admin Workbench:** Review, assign, respond, override,
    release, or mark a request as spam.
10. **Audit & Analytics:** Record decisions and measure quality,
    response time, and false positives.

### Out of scope for the first release

-   Fully autonomous resolution of complex or high-impact cases.
-   Automatically deleting customer submissions.
-   Training a custom large language model from scratch.
-   Treating IP address alone as proof of abuse.
-   Sending unreviewed AI-generated policy, refund, legal, financial, or
    account-security promises.

------------------------------------------------------------------------

## 3. Classification Rules

  -----------------------------------------------------------------------
  Score             Colour            Meaning           Default handling
  ----------------- ----------------- ----------------- -----------------
  0--30             Green             Normal / low risk Enter normal
                                                        queue; safe
                                                        acknowledgement
                                                        may be sent

  31--69            Yellow            Needs review      Enter review
                                                        queue; request
                                                        missing details
                                                        or send a
                                                        cautious
                                                        acknowledgement

  70--100           Red               High risk /       Temporarily hold
                                      suspected spam    or quarantine;
                                                        admin review
                                                        before
                                                        customer-facing
                                                        reply
  -----------------------------------------------------------------------

### Important scoring principles

-   Multiple submissions are one signal, not an automatic spam verdict.
-   A customer sending several messages about an urgent unresolved issue
    may be legitimate.
-   Use content similarity together with timing, account history,
    channel, and behaviour.
-   Shared office, campus, hotel, or carrier IPs can represent many
    genuine users.
-   A high score should be explainable with reason codes such as
    `BURST_SUBMISSIONS`, `NEAR_DUPLICATE`, `SUSPICIOUS_LINKS`, or
    `AUTOMATION_PATTERN`.
-   Administrators can override a score and must select or enter a
    reason.
-   Store the original score and the human override separately.

------------------------------------------------------------------------

## 4. Risk Scoring Design

Start with a configurable rules-based score. This is easier to test and
explain than an opaque model. Add a trained classifier only after
collecting reviewed examples.

### Suggested initial weighted model

  ------------------------------------------------------------------------
  Signal group                        Maximum points Example evidence
  --------------------- ---------------------------- ---------------------
  Submission frequency                            20 Unusually many
  / burst                                            submissions in a
                                                     short window

  Duplicate /                                     20 Same text or highly
  near-duplicate                                     similar content
  content                                            submitted repeatedly

  Content risk                                    25 Repeated promotional
                                                     spam, suspicious
                                                     links, known spam
                                                     phrases

  Behaviour /                                     20 Abnormal timing,
  automation                                         repeated form
                                                     patterns, bot signals

  Account / history                               15 Prior confirmed abuse
  context                                            or suspicious account
                                                     pattern

  **Total**                                  **100** Configurable and
                                                     calibrated using
                                                     observed data
  ------------------------------------------------------------------------

**Illustrative starting thresholds:** - 0--30: Green - 31--69: Yellow -
70--100: Red

These weights are initial design values, not validated performance
claims. Tune them using a labelled test set and monitor false-positive
rates. Do not let any single weak signal (such as one duplicate or one
shared IP) automatically force Red.

### Score calculation workflow

1.  Normalize the submitted text for comparison while preserving the
    original.
2.  Check exact duplicate hashes.
3.  Check near-duplicate similarity against recent requests from the
    same customer/account and relevant scope.
4.  Calculate rate and burst features over configurable windows.
5.  Inspect content and links using safe detection rules/classifiers.
6.  Evaluate behavioural indicators.
7.  Combine weighted signals, cap the result at 100, and emit reason
    codes.
8.  Apply the thresholds and store the scoring version.

### Example

A customer submits three similar messages in ten minutes because a
booking issue remains unresolved. Frequency and similarity increase the
score, but the account has a normal history and the content is a
legitimate support request. The result may be Yellow for review rather
than Red. An administrator can merge or link the submissions without
labelling the customer as a spammer.

------------------------------------------------------------------------

## 5. Priority Management (Separate from Risk)

**Risk answers:** "How suspicious is this submission?" **Priority
answers:** "How quickly should a genuine request be handled?"

Do not sort the entire queue by risk score. A Red request may be held
for review, while an urgent Green request may need immediate attention.

### Suggested priority factors

-   Business urgency and customer impact.
-   Request category and severity.
-   Time waiting and SLA deadline.
-   Customer or booking context, if available and permitted.
-   Whether the request blocks a time-sensitive activity.
-   Agent availability and team ownership.

### Queue behaviour

-   Green: normal operational queue, sorted by priority and SLA.
-   Yellow: review queue, sorted by urgency and review age.
-   Red: restricted review queue; no automatic deletion.
-   A verified urgent request should be escalated even if its risk
    status is Yellow, subject to safe review.

------------------------------------------------------------------------

## 6. Smart Auto-Reply System

### 6.1 Purpose

Provide a fast, useful first response without pretending that an issue
has been resolved. The auto-reply component should use approved
templates and verified knowledge sources. Generative AI may help
classify intent, retrieve approved guidance, and draft a response, but
it must not invent policy or commit to actions the system has not
performed.

### 6.2 Auto-reply decision matrix

  -----------------------------------------------------------------------
  Request condition       Recommended action      Send mode
  ----------------------- ----------------------- -----------------------
  Green + known intent +  Provide a concise       Automatic
  high confidence +       answer and next steps   
  approved answer                                 

  Green + new/unclear     Confirm receipt and     Automatic
  intent                  provide reference       acknowledgement
                          number                  

  Yellow + missing        Ask only for the        Automatic if template
  information             required details        is approved; otherwise
                                                  agent review

  Yellow + uncertain      Acknowledge and state   Automatic
  answer                  that the team is        acknowledgement; no
                          reviewing               speculative answer

  Red / suspected spam    Do not send a detailed  Hold for admin review;
                          response that reveals   optionally send a
                          detection rules         neutral receipt only if
                                                  policy allows

  Sensitive account,      Acknowledge and route   Human-approved response
  payment, refund, legal, to authorized staff     
  safety, or security                             
  issue                                           

  Customer asks for a     Confirm handoff and     Automatic handoff
  human                   route to an agent       acknowledgement
  -----------------------------------------------------------------------

### 6.3 Auto-reply workflow

1.  Receive the classification result, risk reasons, intent, and
    confidence.
2.  Check whether the request is eligible for auto-reply.
3.  Retrieve an approved template or relevant knowledge-base content.
4.  Draft a response using only verified facts from the request and
    approved sources.
5.  Run policy checks: unsupported promises, personal data exposure,
    unsafe links, sensitive topics, and tone.
6.  Send automatically only when the eligibility rules pass; otherwise
    save as a draft for agent approval.
7.  Store the exact message, template/knowledge version, decision, and
    delivery result.
8.  If the customer replies, append it to the same conversation and
    re-evaluate the request without losing history.

### 6.4 Example response templates

**Green --- acknowledgement** \> Hi {{customer_name}}, we've received
your request (Reference: {{request_id}}). Our team is reviewing it and
will update you through this conversation. Thank you.

**Yellow --- missing information** \> Hi {{customer_name}}, we're
reviewing your request (Reference: {{request_id}}). Could you please
share {{required_information}} so we can assist you accurately?

**Unclear request --- safe acknowledgement** \> Hi {{customer_name}},
thanks for contacting us. We've received your message (Reference:
{{request_id}}). Our team will review the details and follow up if
anything else is needed.

**Human handoff** \> Your request (Reference: {{request_id}}) has been
forwarded to our support team for further assistance. A team member will
follow up here.

Do not use the acknowledgement template to imply that a refund,
cancellation, booking change, or other action has already happened.

### 6.5 Auto-reply controls

-   Global enable/disable switch.
-   Per-channel and per-category settings.
-   Allowed intents and approved templates.
-   Confidence threshold, configurable per intent.
-   Maximum automatic replies per request/conversation and cooldown
    period.
-   Loop protection: do not reply to the system's own messages or
    automated mailers.
-   Human handoff and customer request-for-human override.
-   Admin preview, test mode, and emergency kill switch.
-   Delivery status and retry handling with idempotency keys.

------------------------------------------------------------------------

## 7. Spam Protection Controls

### Rate limiting

-   Apply configurable limits per account/customer, session, and IP.
-   Use multiple time windows (for example, short burst and longer
    sustained windows).
-   Prefer account-level limits where identity is reliable.
-   Treat IP as a supporting signal because many users can share one IP.
-   Return a friendly retry message for throttled legitimate users.

### Duplicate detection

-   Exact duplicate: normalized text hash within a time window.
-   Near duplicate: text similarity or embedding similarity within an
    appropriate customer/account scope.
-   Keep separate requests when they have distinct booking references,
    different issues, or meaningful new information.
-   Offer agents a "link/merge as duplicate" action; do not silently
    discard content.

### Additional protections

-   CAPTCHA or proof-of-work only when risk signals justify friction.
-   Honeypot fields and server-side validation.
-   Link reputation and suspicious URL checks.
-   Input length and attachment type/size limits.
-   Bot and abuse monitoring.
-   Safe storage and scanning of attachments.
-   Never expose detailed spam rules to the submitter.

------------------------------------------------------------------------

## 8. Administrator and Agent Dashboard

### Request list columns

-   Customer name / customer ID.
-   Request title and short preview.
-   Request category / detected intent.
-   Submitted timestamp and age.
-   Submission count in the relevant window.
-   Risk score and Green/Yellow/Red status.
-   Priority and SLA status.
-   Assigned team / agent.
-   Auto-reply status (not eligible, drafted, sent, failed, held).
-   Available actions.

### Filters and sorting

-   Colour / risk band.
-   Priority / SLA / age.
-   Intent or category.
-   Customer/account.
-   Assigned agent/team.
-   Auto-reply state.
-   Duplicate or linked request group.

### Request detail view

-   Original customer message and attachments.
-   Risk score, reason codes, and scoring version.
-   Submission timeline and related duplicates.
-   Customer-safe conversation history.
-   Auto-reply draft or sent message.
-   Admin actions: approve, edit, send, hold, release, mark spam,
    restore, override, link, or merge.
-   Audit history.

### Accessibility

Do not rely on colour alone. Show text labels and icons/accessible
status text alongside Green, Yellow, and Red.

------------------------------------------------------------------------

## 9. Data Model (Logical)

  -----------------------------------------------------------------------
  Entity                              Important fields
  ----------------------------------- -----------------------------------
  `Customer`                          id, display_name, account_id,
                                      created_at, status

  `Request`                           id, customer_id, channel, subject,
                                      body, created_at, status, category,
                                      priority, assigned_to

  `RequestSignal`                     id, request_id, signal_type,
                                      signal_value, observed_at

  `RiskAssessment`                    id, request_id, score, colour,
                                      reason_codes, model_version,
                                      assessed_at

  `RequestRelation`                   id, source_request_id,
                                      related_request_id, relation_type,
                                      similarity

  `RateLimitEvent`                    id, customer_key_hash, ip_key_hash,
                                      event_time, outcome

  `ReplyDraft`                        id, request_id, body, source_type,
                                      source_version, confidence, status

  `OutboundMessage`                   id, request_id, body, template_id,
                                      sent_at, delivery_status,
                                      idempotency_key

  `AdminAction`                       id, request_id, admin_id, action,
                                      old_value, new_value, reason,
                                      created_at

  `AuditEvent`                        id, actor_type, actor_id,
                                      request_id, event_type, metadata,
                                      created_at
  -----------------------------------------------------------------------

Store only the data needed for the product purpose. Hash or truncate
IP-related identifiers where possible, restrict access, define retention
periods, and document deletion/export behaviour.

------------------------------------------------------------------------

## 10. Suggested API Contracts

-   `POST /api/requests` --- validate and create a request; return
    request ID and initial status.
-   `GET /api/requests` --- list requests with filters, pagination, and
    sorting.
-   `GET /api/requests/{id}` --- request details, history, risk reasons,
    and reply status.
-   `POST /api/requests/{id}/reassess` --- re-run scoring when
    permitted.
-   `POST /api/requests/{id}/override` --- admin override with mandatory
    reason.
-   `POST /api/requests/{id}/release` --- release a held request.
-   `POST /api/requests/{id}/mark-spam` --- mark as spam with reason.
-   `POST /api/requests/{id}/reply-draft` --- create an auto-reply
    draft.
-   `POST /api/requests/{id}/send-reply` --- send an approved or
    eligible reply.
-   `GET /api/analytics/overview` --- dashboard metrics.

All list APIs should be paginated. Admin-only actions require
authorization and audit records. Use idempotency keys for request
creation and outbound message sending.

------------------------------------------------------------------------

## 11. Phased Implementation Roadmap

### Phase 0 --- Discovery and rules

-   Confirm channels, user roles, request categories, SLA rules, data
    retention, and escalation owners.
-   Define what counts as a duplicate and which content categories are
    sensitive.
-   Agree on auto-reply-eligible intents and approved response
    templates.
-   Create a labelled sample dataset: genuine, duplicate, spam, abusive,
    and ambiguous cases.

**Deliverable:** Signed-off requirements, test cases, and initial rule
configuration.

### Phase 1 --- Intake and request management

-   Build request submission and server-side validation.
-   Persist requests and customer references.
-   Add request list, details, pagination, filters, and timestamps.
-   Add role-based access.

**Deliverable:** Working request-management foundation.

### Phase 2 --- Spam signals and classification

-   Implement rate limits and burst counters.
-   Implement exact and near-duplicate detection.
-   Add configurable rules and reason codes.
-   Calculate risk score and apply Green/Yellow/Red thresholds.
-   Add admin review, override, release, and mark-spam actions.

**Deliverable:** Explainable classification and protected review queues.

### Phase 3 --- Priority engine

-   Implement priority separately from risk.
-   Add SLA age, urgency, and escalation rules.
-   Sort each queue using its own policy.
-   Show why a request is prioritized.

**Deliverable:** Useful agent work queues.

### Phase 4 --- Smart Auto-Reply

-   Create approved templates and a knowledge source.
-   Implement intent detection and confidence checks.
-   Add eligibility rules and safe fallback acknowledgements.
-   Add draft/approval workflow for uncertain or sensitive cases.
-   Add delivery tracking, retries, cooldowns, and loop prevention.

**Deliverable:** Controlled auto-reply for approved scenarios.

### Phase 5 --- Analytics, tuning, and hardening

-   Measure precision, recall, false-positive rate, review workload,
    response time, and auto-reply quality.
-   Tune thresholds using reviewed outcomes.
-   Add monitoring, alerts, backups, audit review, and load testing.
-   Run a pilot with human review before expanding automation.

**Deliverable:** Pilot-ready system with measurable quality and
operational controls.

------------------------------------------------------------------------

## 12. Testing and Acceptance Criteria

### Functional tests

-   A normal request is Green and appears in the normal queue.
-   A repeated but legitimate request is not automatically marked Red.
-   A burst of highly similar suspicious submissions increases risk with
    reason codes.
-   Red requests are held for review and remain recoverable.
-   Admin override changes the effective status while preserving the
    original assessment.
-   Priority ordering does not simply follow risk score.
-   Eligible Green requests receive the correct approved
    acknowledgement.
-   Yellow requests with missing details receive a safe clarification
    request or an agent draft.
-   Red requests do not receive a detailed automated answer by default.
-   Sensitive requests are routed to a human.
-   Repeated events do not create duplicate outbound replies.
-   System-generated messages do not trigger reply loops.

### Quality metrics

-   Spam precision and recall.
-   False-positive rate for genuine customers.
-   Percentage of requests sent to human review.
-   Median time to first acknowledgement.
-   Auto-reply delivery and failure rate.
-   Percentage of auto-replies edited or rejected by agents.
-   Customer follow-up rate after auto-reply.
-   SLA compliance and queue waiting time.

### Release gates

-   No automatic deletion of customer submissions.
-   Every Red classification has explainable reason codes.
-   Admin override and audit trail work end-to-end.
-   Auto-reply has a kill switch and safe fallback.
-   Sensitive categories cannot be auto-resolved.
-   Security and authorization tests pass.

------------------------------------------------------------------------

## 13. Risks and Mitigations

  -----------------------------------------------------------------------
  Risk                                Mitigation
  ----------------------------------- -----------------------------------
  Genuine customer incorrectly marked Multi-signal scoring, human review,
  Red                                 override, false-positive monitoring

  Shared IP causes unfair throttling  Combine IP with account/session
                                      signals; use graduated limits

  Similar wording but different       Compare customer and reference
  issues                              context; allow agent unlinking

  AI invents policy or promises       Approved knowledge only; confidence
                                      gates; human approval

  Auto-reply loop                     Message-origin checks, idempotency,
                                      cooldowns

  Duplicate replies during retries    Idempotency keys and outbound
                                      message state

  Sensitive information exposed       Role-based access, data
                                      minimization, redaction, audit

  Rules become outdated               Versioned configuration and
                                      periodic review
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 14. Recommended MVP

For a realistic first release, implement in this order:

1.  Request intake, persistence, and agent/admin dashboard.
2.  Rules-based risk score, duplicate detection, rate limiting, and
    reason codes.
3.  Green/Yellow/Red queues with admin override and audit history.
4.  Priority/SLA sorting separate from risk.
5.  Safe automatic acknowledgements for Green requests.
6.  Yellow clarification templates and agent-approved drafts.
7.  Expand to intent-based answers only after knowledge sources and
    evaluation are reliable.

**Final design principle:** Automate repetitive, low-risk work; assist
humans with uncertain work; hold suspicious work for review; and never
let a risk score alone deny a genuine customer help.
