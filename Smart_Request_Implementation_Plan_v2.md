# Smart Request Classification, Prioritization & Auto-Reply System

## Implementation Plan v2 (Document 2 of 3)

**Companion documents:** `Smart_Request_Requirements_Analysis.md` (why) and `Smart_Request_Architecture_Design_v2.md` (structure).
**Built on:** the original brief and your first Implementation Plan, extended with concrete scoring rules, hard rules, a flood rule, a decision algorithm for auto-replies, test cases and a staged rollout.

> **Note on numbers:** every point value, limit and threshold below is an **initial default** chosen to be explainable and safe. None is a validated performance claim. Calibrate them on a labelled dataset and in shadow mode (section 10 and 11) before relying on them.

---

## 1. Summary and principles

Build an agent that receives customer requests, scores each one from 0 to 100 for risk, classifies it Green, Yellow or Red, orders genuine work by priority, sends safe automatic replies, and lets administrators review and override everything.

**Principles**

1. **Three independent decisions:** risk (is it suspicious?), priority (how soon?), reply (what do we say, if anything?).
2. **Never lose a genuine customer:** Red means *held for review*, never deleted.
3. **Explain every decision:** score, reason codes and scoring version are always visible to staff.
4. **Repetition is not spam:** repeated submissions are one signal and cannot reach Red alone.
5. **Safe by default:** approved templates first, humans for sensitive or uncertain cases, kill switches everywhere.
6. **Simple first:** rules before machine learning, one deployable application before microservices.

## 2. Scope and MVP

### 2.1 In scope

Request intake and validation, identity and session context, duplicate and frequency analysis, content, behaviour and account signals, risk scoring and colour classification, priority engine, smart auto-reply, agent and admin workbench, audit and analytics.

### 2.2 Out of scope for the first release

- Fully autonomous resolution of complex, financial or account-security cases.
- Automatic deletion of any submission.
- Training a custom language model from scratch.
- Treating an IP address alone as proof of abuse.
- Sending unreviewed AI-written policy, refund, legal or financial promises.

### 2.3 MVP definition

The smallest release that meets the brief:

1. Intake, persistence and the dashboard list with all required columns.
2. Rules-based scoring with reason codes, duplicate detection and rate limiting.
3. Green, Yellow and Red handling with admin override, release, mark-spam and audit.
4. Priority sorting separate from risk.
5. Automatic **acknowledgements** for Green requests and **clarification** replies for Yellow requests with missing details (approved templates only).

Everything else (knowledge-based answers, AI-drafted replies, semantic similarity at scale) comes after the MVP is measured.

## 3. Roles and responsibilities

| Role | Responsibilities |
|---|---|
| Product owner | Approves scope, categories, SLA targets and the sensitive-topic list |
| Backend developer | Intake, scoring, priority, auto-reply engine, APIs, workers |
| Frontend developer | Workbench list, detail view, review actions, accessibility |
| Support lead or admin | Writes and approves templates and knowledge articles, labels the golden dataset, reviews held items |
| Security or privacy reviewer | Threat model review, retention rules, access control sign-off |
| QA | Test plan, golden dataset checks, load and security tests |

A two-person team can combine these: one person owns backend and scoring, the other owns frontend, templates and testing.

---

## 4. Risk scoring specification

The risk score is the capped sum of five signal groups, followed by hard rules. Each signal emits a **reason code** so staff can see why a score was given.

| Group | Max points |
|---|---|
| Frequency and burst | 20 |
| Duplicate and near-duplicate | 20 |
| Content risk | 25 |
| Behaviour and automation | 20 |
| Account and history | 15 |
| **Total** | **100** |

### 4.1 Frequency and burst signals (max 20)

Counted per customer key (account, else session) **after** idempotent retries are collapsed.

| Signal | Condition (default) | Points | Reason code |
|---|---|---|---|
| Burst, 10 minutes | 1 to 2 submissions | 0 | none |
| | 3 submissions | 15 | `BURST_SUBMISSIONS` |
| | 4 to 5 submissions | 18 | `BURST_SUBMISSIONS` |
| | 6 or more | 20 | `BURST_SUBMISSIONS` |
| Sustained, 60 minutes | 8 to 14 submissions | 12 | `SUSTAINED_SUBMISSIONS` |
| | 15 or more | 18 | `SUSTAINED_SUBMISSIONS` |
| Coordinated | 10 or more distinct accounts from one IP key in 10 minutes **and** content similarity 0.8 or higher | 10 | `COORDINATED_BURST` |

Group points = the highest applicable value, capped at 20. Different accounts behind one shared IP with different content earn **no** frequency points.

### 4.2 Duplicate and near-duplicate signals (max 20)

| Signal | Condition (default) | Points | Reason code |
|---|---|---|---|
| Same-customer duplicates in 24 hours | 1 earlier near-duplicate | 8 | `NEAR_DUPLICATE` |
| | 2 earlier near-duplicates | 16 | `NEAR_DUPLICATE` |
| | 3 or more | 20 | `NEAR_DUPLICATE` |
| Cross-customer copy | Same normalised text from 5 or more distinct customers in 60 minutes | 20 | `CROSS_CUSTOMER_COPY` |

**Follow-up exemption:** if a later message contains a new booking reference, a new attachment, or at least 25 percent new content, treat it as `FOLLOW_UP`: 0 points, linked to the same thread. A near-duplicate threshold of 0.85 similarity and an exact-match hash are starting values (see Architecture 8.2).

### 4.3 Rate limiting

Rate limits protect the system; they are not a spam verdict.

| Key | Default limit | Role |
|---|---|---|
| Customer / account | 5 per minute, 30 per hour | Primary key when identity is reliable |
| Session | 10 per minute | Secondary |
| IP-derived key (hashed) | 60 per minute, 600 per hour | Supporting only; high because IPs are shared |

- Over a hard limit the API returns `429 Too Many Requests` with a retry interval and a friendly message.
- Each limited attempt records a `RATE_LIMIT_HIT` signal. It adds no points by itself.
- Add a CAPTCHA or other challenge only when the limit is approached **and** another risk signal is present.

### 4.4 Content, behaviour, account signals and hard rules

**Content risk (max 25)**

| Signal | Condition | Points | Reason code |
|---|---|---|---|
| Spam phrases | Promotional, adult, get-rich or SEO patterns | 8 | `SPAM_PHRASES` |
| Suspicious links | 2 or more URLs, or a shortened or redirecting URL | 8 | `SUSPICIOUS_LINKS` |
| High link ratio | Links make up over 40 percent of the text | 5 | `HIGH_LINK_RATIO` |
| Mild abuse | Rude or profane language | 5 | `ABUSE_MILD` (also a flag) |
| Low-quality text | Gibberish, all capitals or empty body | 4 | `LOW_QUALITY_TEXT` |
| Obfuscation | Hidden characters or encoded text | 5 | `OBFUSCATION` |

**Behaviour and automation (max 20)**

| Signal | Condition | Points | Reason code |
|---|---|---|---|
| Fast form | Submitted under 2 seconds after the page loaded | 8 | `FAST_FORM` |
| Missing client token | No valid client challenge token | 6 | `NO_CLIENT_TOKEN` |
| Machine-like timing | Very regular intervals across 5 or more submissions | 6 | `MACHINE_TIMING` |
| Automation agent | Headless or known automation user agent | 6 | `AUTOMATION_UA` |
| Challenge failed | CAPTCHA or proof-of-work failed | 6 | `CHALLENGE_FAILED` |

**Account and history (max 15)**

| Signal | Condition | Points | Reason code |
|---|---|---|---|
| Disposable or unverified email | Disposable domain or unverified address | 5 | `UNVERIFIED_EMAIL` |
| New and unverified | Account or session under 1 hour old, not verified | 5 | `NEW_UNVERIFIED` |
| Prior confirmed spam | 1 confirmed case | 8 | `PRIOR_SPAM` |
| | 2 or more | 15 | `PRIOR_SPAM` |

**Hard rules.** These set a minimum score regardless of the weighted sum. Each stores its reason code; an allowlist cannot bypass H1 or H4.

| Rule | Condition | Minimum score | Reason code |
|---|---|---|---|
| H1 | URL matches a malicious-link list | 85 | `MALICIOUS_URL` |
| H2 | Sender or customer is on the admin blocklist | 90 | `BLOCKED_SENDER` |
| H3 | Hidden honeypot field was filled | 85 | `HONEYPOT_FILLED` |
| H4 | Severe abuse or a threat of harm | 75 | `SEVERE_ABUSE_THREAT` plus `SAFETY_FLAG` |

### 4.5 Red guard, flood rule, invariants and examples

**Invariants (each has a test)**

- **INV1:** frequency plus duplicate points can never exceed 40, so repetition alone **cannot reach Red** (T03).
- **INV2:** without a hard rule, reaching 70 needs signals from at least four of the five groups, because the three largest caps sum to 65.
- **INV3:** customers with `TRUSTED` level have their additive score capped at 69. Red then comes only from a hard rule or the flood rule.
- **INV4:** no single weak signal (one duplicate, one shared IP, one link) can force Red.

**Flood rule (default).** If one customer key sends **25 or more** near-identical submissions within 60 minutes (after idempotent retries are collapsed), the first request stays in the Yellow review queue as the **canonical request**. Surplus copies are marked `FLOOD_SURPLUS`, held, and grouped under the canonical request. The customer receives one acknowledgement. Nothing is deleted.

**Worked examples**

| # | Scenario | Signals | Score | Result |
|---|---|---|---|---|
| E1 | Trusted customer sends 3 similar messages in 10 minutes about a booking issue | Burst 15, near-duplicates (2) 16 | 31 | Yellow; link as a duplicate group; one acknowledgement |
| E2 | One normal request | none | 0 | Green |
| E3 | New unverified account sends 8 identical promotional messages with 3 links in 5 minutes, form filled in under 2 seconds, no token | Burst 20, duplicates 20, content 21, behaviour 14, account 10 | 85 | Red; held |
| E4 | 40 different verified users on one campus network each send one request | No same-customer signals | 0 each | Green; no throttling |
| E5 | One real customer writes an all-capital rude complaint | Low-quality 4, mild abuse 5 | 9 | Green with `ABUSE_MILD` flag; priority unaffected |
| E6 | Bot fills the hidden honeypot field | Hard rule H3 | 85 | Red; held |
| E7 | A stuck form creates 30 near-identical requests in 20 minutes | Burst 20, duplicates 20 for the canonical request | 40 | First request Yellow; surplus held under flood rule |

### 4.6 Score calculation, thresholds and handling

**Calculation steps**

1. Normalise the text and keep the original (Architecture 8.2).
2. Evaluate hard rules.
3. Compute each group's points and apply group caps.
4. Sum, cap at 100, then apply any hard-rule minimum.
5. Apply the trusted-customer cap (INV3).
6. Map to a colour, store the assessment with reason codes, a signal breakdown and the scoring version.

The calculation is a **pure function** of the signals and the configuration version, so the same input always gives the same score (T30).

| Score | Colour | Queue | Default handling |
|---|---|---|---|
| 0 to 30 | Green | Normal queue | Process normally; safe acknowledgement may be sent |
| 31 to 69 | Yellow | Review queue | Reviewer checks, links duplicates, requests missing details |
| 70 to 100 | Red | Held queue | Held for admin review; no detailed automatic reply; recoverable |

---

## 5. Priority specification (separate from risk)

Risk answers "how suspicious?". Priority answers "how soon?". Priority applies to every non-held request and orders work **within** each queue.

| Factor | Max | Default rule |
|---|---|---|
| Severity (by intent or category) | 40 | Service-affecting 40; payment or account access 30; change or cancellation 25; general question 10; feedback 5 |
| Time sensitivity | 30 | Deadline or service date within 24 hours 30; 72 hours 20; 7 days 10; none 0 |
| SLA pressure | 20 | Elapsed share of target: 100 percent or more 20; 75 percent 14; 50 percent 8; below 0 |
| Customer impact | 10 | Strategic tier 10; standard 0 |

Priority levels: **P1** 75 or more, **P2** 50 to 74, **P3** 25 to 49, **P4** under 25. Store the factor breakdown so the UI can show why a request is ranked where it is.

**Queue ordering**

| Queue | Sort order |
|---|---|
| Normal (Green) | Priority score descending, SLA due ascending, created ascending |
| Review (Yellow) | Urgent flag first, then priority descending, then age |
| Held (Red) | Oldest first, grouped under any canonical request |

A Yellow request at P1 is flagged **Urgent review** and appears in a dedicated widget; it is not hidden by its colour.

**Red review SLA (default):** first review within 4 business hours. The lead is alerted when a held item is nearing or past the SLA. Held items are **never auto-released**.

---

## 6. Smart Auto-Reply specification

### 6.1 Purpose and stages

Give a fast, useful first response without implying the issue is solved. Generative AI may help detect intent, retrieve approved guidance and draft text, but it must not invent policy or promise actions the system has not performed.

| Stage | Capability | Gate to move on |
|---|---|---|
| 0 Shadow | Decide replies but send none; compare with what agents did | Agreement with human choices is acceptable |
| 1 Acknowledge | Green acknowledgements with reference number | No loops or duplicates; delivery stable |
| 2 Clarify | Yellow missing-information templates | Low edit and rejection rate |
| 3 Answer | Approved knowledge answers for a few intents | Measured accuracy and acceptance per intent |
| 4 AI drafts | AI drafts for agent approval | Agent acceptance rate meets target |
| 5 Selective auto-send | AI-assisted auto-send for low-risk intents (optional) | Sustained quality over a review period |

### 6.2 Decision algorithm

Evaluate in order; the first matching rule decides.

1. **Kill switch or channel disabled** gives `NO_REPLY`.
2. **System or automated sender** (bounce, out-of-office, own domain, auto-generated headers) gives `NO_REPLY` (section 6.4).
3. **Red or any hard rule** gives `HOLD_FOR_ADMIN`. An optional neutral receipt is sent only to a verified sender and only if policy allows.
4. **Sensitive category** (payment, refund, legal, security, safety) or the customer asked for a human gives `HUMAN_HANDOFF` with an acknowledgement only.
5. **Reply budget exceeded** (default: 2 automatic replies per conversation per 24 hours, 10-minute cooldown) gives `NO_REPLY`.
6. **Duplicate group already acknowledged** gives `NO_REPLY` (one acknowledgement per group).
7. **Yellow:** required details missing and an approved template exists gives `AUTO_ASK_CLARIFICATION`; otherwise `AUTO_ACKNOWLEDGE` (cautious wording) or `DRAFT_FOR_AGENT`.
8. **Green:** known intent, confidence at or above the intent's threshold, an approved knowledge article, and no action claims gives `AUTO_ANSWER` (Stage 3 onward); otherwise `AUTO_ACKNOWLEDGE`.

Every result must then pass the **safety gate** (6.4). A failure downgrades the reply to `DRAFT_FOR_AGENT`.

### 6.3 Templates

Templates are versioned, approved and use placeholders filled only from validated data.

**Acknowledgement (Green)**
> Hi {{customer_name}}, we've received your request (Reference: {{request_id}}). Our team is reviewing it and will update you in this conversation. Thank you.

**Clarification (Yellow, missing details)**
> Hi {{customer_name}}, we're reviewing your request (Reference: {{request_id}}). Could you please share {{required_information}} so we can help you accurately?

**Safe acknowledgement (unclear intent)**
> Hi {{customer_name}}, thanks for contacting us. We've received your message (Reference: {{request_id}}). Our team will review the details and follow up if anything else is needed.

**Human handoff**
> Your request (Reference: {{request_id}}) has been passed to our support team. A team member will follow up here.

**Duplicate group note (appended once to the canonical acknowledgement)**
> We noticed you sent more than one message about this. We've linked them under the same reference so you don't need to resend.

Rules: never state that a refund, cancellation, booking change or other action has happened unless a successful transaction result is attached; do not promise a response time unless it comes from configuration.

### 6.4 Safety gate and loop protection

**Safety gate checks (all required for automatic send)**

- The request is eligible and not held, sensitive or user-blocked.
- Every factual statement is traceable to an approved source or template.
- No personal or account data beyond what the customer already supplied.
- No claim of a completed action without a transaction result.
- Links are on the approved domain list.
- Recipient matches the verified sender; reply goes through the original channel.
- Not a duplicate of an earlier automatic reply; reply budget not exceeded.

**Email loop and back-scatter protection**

- Do not reply to messages that carry an `Auto-Submitted` header other than `no`, or `Precedence: bulk` or `junk`, or list headers.
- Do not reply to bounces, delivery failures, out-of-office messages or the system's own addresses.
- Mark outgoing automatic replies with `Auto-Submitted: auto-replied`.
- Do not send replies to unverified senders on Red requests (avoids back-scatter to forged addresses).

**Prompt-injection stance:** customer text is untrusted data. The drafting model receives only the minimum fields it needs, has no tools or secrets, must return structured output, and any customer instruction to change behaviour is ignored and flagged.

### 6.5 Controls

- Global, per-channel and per-intent enable switches.
- Approved intents, templates and per-intent confidence thresholds.
- Reply budget, cooldown and duplicate-group suppression.
- Admin preview and test mode; emergency kill switch that takes effect within seconds while intake continues.
- Delivery tracking with idempotency keys, bounded retries and a dead-letter list.

---

## 7. Dashboard specification

### 7.1 Request list columns

Customer name or ID, request title and preview, detected intent, submitted timestamp and age, submission count (current window and total), risk score, colour with text label, priority and SLA state, assigned team or agent, auto-reply state (not eligible, drafted, sent, failed, held) and row actions.

### 7.2 Layout, filters and sorting

- Default view: all actionable requests sorted by priority descending. A pinned **Held for review (n)** section at the top for admins prevents held items being forgotten.
- Tabs: Normal, Review, Held, All.
- Filters: colour, priority, SLA state, intent, customer, assignee, auto-reply state, duplicate group, date range.
- Sort options: priority (default), risk score, submitted time, SLA due, submission count.

### 7.3 Request detail view

Original message and attachments; score, reason codes with points, scoring version; **timestamped submission history** and linked duplicates; conversation thread; auto-reply draft or sent message; priority breakdown; admin action history.

### 7.4 Actions

Assign, reply, approve or edit a draft, link or merge duplicates, unlink, hold, release, mark spam, restore, override colour (reason required), reassess, add to blocklist or allowlist (admin).

### 7.5 Accessibility and usability

Colour is never the only indicator: show text labels and icons. Keyboard navigation for the list and actions, readable contrast, and a clear empty, loading and error state on every screen.

---

## 8. Phased roadmap

Effort sizes are relative: S small, M medium, L large.

### Phase 0: Decisions and foundations (S)
- [ ] Confirm channels, roles, categories, SLA targets, sensitive topics, retention.
- [ ] Choose the tech stack and set up repository, CI and environments.
- [ ] Draft templates; start the golden dataset.
**Exit:** signed-off requirements, config file format, initial test cases.

### Phase 1: Intake and workbench skeleton (M)
- [ ] Request API with validation and idempotency keys; persist before acknowledging.
- [ ] Customers and requests tables; audit log basics.
- [ ] Role-based access; request list and detail screens with pagination.
**Exit:** requests can be created, listed and opened by the right roles only (T25).

### Phase 2: Signals and scoring v1 (L)
- [ ] Rate limiter and burst counters.
- [ ] Normalisation, exact hash and near-duplicate matching.
- [ ] Content, behaviour and account signals; hard rules; flood rule.
- [ ] Scoring function, reason codes, scoring version, colour mapping.
**Exit:** tests T01 to T10 pass; same input gives the same score (T30).

### Phase 3: Review, override and audit (M)
- [ ] Override with mandatory reason; release; mark spam; restore; blocklist and allowlist.
- [ ] Effective-status logic; audit trail for every action.
**Exit:** tests T11 to T14 pass.

### Phase 4: Priority engine and queues (M)
- [ ] Priority score, SLA timers, queue sorting, urgent-review widget, held-age alerts.
**Exit:** T15 passes; queue orders match the specification.

### Phase 5: Smart Auto-Reply stages 1 and 2 (L)
- [ ] Template store and versioning; decision algorithm; safety gate.
- [ ] Outbound service with idempotency, retries, cooldowns, loop protection.
- [ ] Draft and approval workflow; kill switch; shadow mode first.
**Exit:** tests T16 to T24 and T27 pass; shadow results reviewed.

### Phase 6: Hardening, calibration and pilot (L)
- [ ] Calibrate weights and thresholds on the golden dataset; review sampled decisions.
- [ ] Load, security and accessibility testing; monitoring and alerts.
- [ ] Pilot with human review before widening automation.
**Exit:** all release gates in section 13 are met.

### Phase 7 and later (post-MVP)
Knowledge-based answers, AI drafts, semantic similarity at scale, trained classifier, multilingual replies, analytics improvements.

**If time is very short**, build in this order: Phases 1, 2 (scoring and dedupe), a minimal Phase 3 (override and audit), priority sorting, then Green acknowledgements.

---

## 9. Configuration catalogue

All tunable values live in a versioned configuration with validation and approval before publishing.

```yaml
scoring_version: rules-v1
thresholds:
  green_max: 30
  yellow_max: 69          # 70 and above is Red
group_caps: {frequency: 20, duplicate: 20, content: 25, behaviour: 20, account: 15}
frequency:
  burst_window_min: 10
  burst_points: {3: 15, 4: 18, 6: 20}
  sustained_window_min: 60
  sustained_points: {8: 12, 15: 18}
duplicate:
  near_duplicate_similarity: 0.85
  near_duplicate_window_hours: 24
  points: {1: 8, 2: 16, 3: 20}
  cross_customer_copy: {customers: 5, window_min: 60, points: 20}
  follow_up_new_content_ratio: 0.25
flood: {submissions: 25, window_min: 60}
hard_rules: {malicious_url: 85, blocked_sender: 90, honeypot: 85, severe_abuse: 75}
trusted_cap: 69
rate_limits:
  customer: {per_minute: 5, per_hour: 30}
  session: {per_minute: 10}
  ip: {per_minute: 60, per_hour: 600}
priority:
  levels: {p1: 75, p2: 50, p3: 25}
red_review_sla_hours: 4
auto_reply:
  enabled: true
  stage: 1
  budget_per_conversation_24h: 2
  cooldown_minutes: 10
  intents:
    refund: {mode: handoff}
    payment: {mode: handoff}
    general_question: {mode: acknowledge, min_confidence: 0.80}
```

Validation at publish: group caps sum to 100, thresholds do not overlap, points never exceed caps, required fields present. Publishing needs a second approver (maker-checker).

---

## 10. Testing and calibration

### 10.1 Approach

- **Unit tests** for each signal and the scoring function.
- **Property tests** for the invariants (INV1 to INV4).
- **Integration tests** for the pipeline, outbox, workers and APIs.
- **Scenario tests** from the golden dataset.
- **Security, load and accessibility tests** before the pilot.

### 10.2 Test cases

| ID | Scenario | Expected result |
|---|---|---|
| T01 | One normal request | Green, normal queue, acknowledgement sent once |
| T02 | Trusted customer sends 3 similar messages in 10 minutes | Yellow, linked as a duplicate group, one acknowledgement, never Red |
| T03 | Any mix of frequency and duplicate signals | Combined points never exceed 40 |
| T04 | New account, promotional text, suspicious links, bot signals | Red, held, reason codes shown |
| T05 | 30 verified customers behind one IP with different content | No Red, no throttling |
| T06 | Honeypot field filled | Red via H3 |
| T07 | URL on malicious list | Red via H1 |
| T08 | 25 or more near-identical submissions in 60 minutes | Surplus held; canonical stays Yellow and visible |
| T09 | Rude but genuine complaint | `ABUSE_MILD` flag, not Red, priority unchanged |
| T10 | Message containing a threat of harm | Red hold with safety flag escalated |
| T11 | Admin overrides Red to Green | Effective colour changes; original assessment preserved; audit entry |
| T12 | Override without a reason | Rejected with a validation error |
| T13 | Non-admin attempts an override | Forbidden (403) |
| T14 | Red request release and restore | Request never deleted; release and restore work |
| T15 | Urgent Yellow request | Appears in the urgent-review widget and ranks above routine items in its queue |
| T16 | Duplicate group of 4 messages | One acknowledgement for the group |
| T17 | Yellow request missing details | Clarification template sent or agent draft created |
| T18 | Refund or payment request | Handoff acknowledgement only; no answer content |
| T19 | Customer asks for a human | Handoff, no further automatic answers |
| T20 | Inbound with auto-generated headers, bounce or out-of-office | No reply |
| T21 | Event delivered twice or send retried | Exactly one outbound message |
| T22 | Language model unavailable | Template fallback; intake unaffected |
| T23 | Prompt-injection text in a request | Instruction ignored, reply unchanged, request flagged |
| T24 | Draft claims "your refund has been processed" with no transaction result | Safety gate blocks it |
| T25 | Customer A requests customer B's record | Denied (object-level authorisation) |
| T26 | Hard rate limit reached | `429` with retry interval; `RATE_LIMIT_HIT` recorded; not Red by itself |
| T27 | Kill switch turned on | Auto-replies stop within seconds; intake continues |
| T28 | Dashboard use with keyboard and screen reader | Status text and labels present; actions reachable |
| T29 | Invalid configuration (caps not summing to 100, overlapping thresholds) | Publishing rejected |
| T30 | Same input and same configuration version | Same score and reason codes |

### 10.3 Golden dataset and calibration

1. Collect a labelled set: genuine single, genuine repeated, follow-ups, shared-IP, incomplete, abusive, spam, bot, flood, and ambiguous cases. Include edge cases near 30/31 and 69/70.
2. Two reviewers label each item; resolve disagreements.
3. Run the scorer; compute precision, recall and false-positive rate per colour.
4. Adjust points and thresholds; re-run; never tune on the same items used to report results.
5. Re-run after every configuration change and on a regular schedule.

### 10.4 Other test areas

Load tests for intake bursts and queue depth; security tests (IDOR, XSS, injection, rate-limit bypass, attachment handling); accessibility checks; failure tests (database slow, worker crash, email provider down).

---

## 11. Rollout and operations

**Rollout path**

1. **Shadow mode:** the system scores and decides replies but changes nothing customer-facing. Compare with human decisions.
2. **Assisted mode:** staff see scores and drafts; humans send everything.
3. **Partial automation:** enable Green acknowledgements, then Yellow clarifications, with the kill switch ready.
4. **Expand** to knowledge answers only after measured quality.

Use feature flags per stage, channel and intent. Keep a documented rollback: disable auto-reply, keep intake and scoring.

**Customer correction path:** held items are reviewed within the Red review SLA. Provide a way for customers who believe they were wrongly handled to reach support (for example a contact route in the neutral receipt where allowed), and let staff restore a request in one action.

**Operations**

- Monitor queue depth and age, scoring latency, Red share versus baseline, override rate, held-item age, delivery failures and model errors (Architecture 13).
- Weekly sample review of Red and Yellow decisions; track false positives.
- Review the blocklist, templates and knowledge articles on a schedule.
- Keep a short runbook: spam wave, email provider outage, model outage, wrong templates sent, configuration rollback.

---

## 12. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Genuine customer marked Red | Multi-signal scoring, invariants, held not deleted, review SLA, override |
| Shared IP causes unfair throttling | Account-first keys, high IP limits, graduated challenges |
| Similar wording but different issues | Compare booking references and new content; allow unlinking |
| AI invents policy or promises | Approved sources only, confidence gates, safety gate, staged rollout |
| Auto-reply loops | Header checks, reply budget, cooldown, one acknowledgement per group |
| Duplicate replies on retries | Idempotency keys and outbound message state |
| Sensitive data exposed | Minimisation, redaction, role-based access, audit |
| Held queue forgotten | Pinned held section, age alerts, review SLA |
| Rules go stale as spam changes | Versioned configuration, monitoring, scheduled recalibration |

## 13. Release gates (definition of done)

- [ ] No request is ever deleted by automation.
- [ ] Every Red classification shows reason codes and a scoring version.
- [ ] Repetition alone can never produce Red (T03 passes).
- [ ] Override, release and audit work end to end.
- [ ] Priority ordering is separate from the risk score.
- [ ] Auto-reply has a kill switch, a safe fallback and loop protection.
- [ ] Sensitive categories are never auto-resolved.
- [ ] Authorisation, injection and XSS tests pass.
- [ ] Shadow-mode results reviewed and thresholds calibrated on a golden dataset.
- [ ] Monitoring and alerts live; rollback tested.

## 14. Post-MVP backlog

Semantic duplicate search at scale, trained spam and intent classifiers using reviewed labels, multilingual templates, customer self-service status page, richer analytics, integration with an existing helpdesk, appeal workflow, scheduled blocklist enrichment.

**Final design principle:** automate repetitive, low-risk work; assist humans with uncertain work; hold suspicious work for review; and never let a risk score alone deny a genuine customer help.
