# Smart Request Classification, Prioritization & Auto-Reply System

## Requirements Analysis (Document 1 of 3)

**Companion documents:** `Smart_Request_Implementation_Plan_v2.md` (how to build it) and `Smart_Request_Architecture_Design_v2.md` (how it is structured).
**Inputs reviewed:** the original feature brief, your `Smart_Request_Implementation_Plan.md`, and your `Smart_Request_Architecture_Design.md`.
**Status:** analysis and recommendations. Numbers marked *initial* or *default* are design starting points to be calibrated on real data, not validated results.

---

## 1. The problem in plain words

The agent receives a large volume of customer submissions. Some are genuine, some are repeated, some are incomplete, and some are spam or abuse. The system must:

1. **Sort** every request into Green, Yellow or Red using a 0 to 100 risk score.
2. **Protect** the queue from spam without punishing genuine customers who simply write twice.
3. **Order** the work so genuine, urgent requests are handled first.
4. **Reply** automatically and safely (new requirement: Smart Auto-Reply).
5. **Keep humans in control** through review, override and an audit trail.

**One sentence to remember:** *classify risk, prioritize service, and automate replies are three related but independent decisions.*

## 2. What success looks like

| Outcome | How we will know |
|---|---|
| Genuine customers are not blocked | Low false-positive rate on reviewed Red and Yellow cases |
| Spam stops cluttering the work queue | Most confirmed spam lands in Red and is held, not worked by agents |
| Urgent work is seen first | Median time to first human action for P1 requests is low and tracked |
| Customers get a fast, safe first reply | Median time to first acknowledgement; no wrong promises sent |
| Admins trust the system | Every score has reason codes; overrides work; nothing is silently deleted |

## 3. Requirement breakdown and traceability

Plan sections are in `Smart_Request_Implementation_Plan_v2.md`; Arch sections are in `Smart_Request_Architecture_Design_v2.md`; test IDs (T01 to T30) are in Plan section 10.

| ID | Requirement (from the brief) | Plan section | Arch section | Verified by |
|---|---|---|---|---|
| R1 | Green = normal; Yellow = needs review; Red = high risk or suspected spam | 4.6 | 4.8, 5 | T01, T02, T04 |
| R2 | Pipeline: receive, analyse content, check frequency and duplicates, detect suspicious behaviour, score, classify, sort, allow override | 4, 5, 8 | 3, 6 | T01 to T15 |
| R3.1 | Rate limiting per user and IP | 4.3, 9 | 4.3, 8.1 | T05, T26 |
| R3.2 | Duplicate request detection | 4.2 | 8.2 | T02, T08 |
| R3.3 | Repeated submission monitoring | 4.1 | 8.1, 8.2 | T02, T03 |
| R3.4 | Automated spam detection | 4.4 | 4.5, 8.3 | T04, T06, T07 |
| R3.5 | Request history with timestamps | 7.3 | 7 | T30 |
| R3.6 | Admin override | 8 (Phase 3) | 5, 6.3 | T11 to T14 |
| R4 | Multiple submissions alone must not mark a customer as spam | 4.5 | 8.3 | T02, T03, T05 |
| R5 | Risk 0 to 100 with thresholds 0 to 30, 31 to 69, 70 to 100 | 4.6 | 8.3 | T01, T04, T29 |
| R6 | Dashboard with name, details, timestamp, submission count, score, colour, priority sorting, review actions | 7 | 4.12 | T15, T28 |
| R7 | Red requests flagged or temporarily held, never auto-deleted | 4.6, 13 | 5 | T14 |
| R8 | Smart auto-reply (added requirement) | 6 | 4.9 to 4.11 | T16 to T24, T27 |

## 4. Interpretation decisions

The brief contains a few tensions. These are the decisions taken in the v2 documents and why.

| Question | Decision | Reason |
|---|---|---|
| Red includes "excessive duplicate submissions", yet multiple submissions alone must not mean spam. | Repetition signals alone can reach at most 40 points (Yellow). A **flood rule** (default 25 near-identical submissions in 60 minutes) holds only the **surplus copies**. The first request stays visible as the canonical request. | Excessive duplicates are handled without ever losing the customer's real issue. |
| Abusive content is Red, yet upset customers are often rude. | Mild rudeness adds a few points and an `ABUSE_MILD` flag. **Severe** abuse or threats trigger a hard rule (Red, held, safety flag). | Avoids punishing frustrated but genuine customers. |
| "Sort by priority" vs the risk score. | Priority is a separate score. Risk decides which queue a request enters; priority orders work within a queue. | A urgent Green request must outrank a routine one; a Red request is held regardless of urgency. |
| IP-based rate limiting vs shared networks. | Account or session is the primary key. IP uses much higher limits and acts as a supporting signal. | Offices, campuses, hotels and mobile carriers share IPs. |
| Should Red requests get an auto-reply? | No detailed reply. An optional neutral receipt only to a verified sender, and never revealing detection rules. | Prevents tipping off spammers and email back-scatter to forged senders. |
| Threshold boundaries. | Scores are whole numbers. 30 is Green, 31 is Yellow, 69 is Yellow, 70 is Red. | Removes ambiguity at the edges. |
| Admin override scope. | An override changes the **effective** colour and never edits the original assessment. | Keeps audit integrity and supports tuning. |
| Auto-reply to duplicates. | One acknowledgement per duplicate group, not one per message. | Prevents flooding a customer who sent several messages. |

## 5. Stakeholders and what each needs

| Persona | Needs |
|---|---|
| Customer | A fast acknowledgement, a reference number, no wrong promises, a way to reach a human |
| Support agent | A prioritized queue, a clear reason for each classification, safe reply drafts |
| Admin or team lead | Control: override, release, mark spam, tune thresholds, review held items and metrics |
| Security or abuse analyst | Spam patterns, blocklists, audit trail, minimal personal data kept |
| Product or operations owner | Measurable accuracy, workload reduction and response time |

## 6. Key risks of this type of system

| Risk | Impact | Primary control |
|---|---|---|
| False positive: a genuine request marked Red | Customer ignored | Multi-signal scoring, Red guard, held not deleted, review SLA, override |
| False negative: spam reaches agents | Wasted time | Hard rules, behaviour signals, calibration |
| Auto-reply loops with other bots or mailers | Mail storms | Auto-submitted header checks, reply budget, cooldown |
| Back-scatter to forged email senders | Reputation damage | No replies to unverified Red senders |
| AI invents policy or promises | Legal and trust damage | Approved templates and sources only, safety gate |
| Prompt injection in customer text | Manipulated replies | Treat text as data; no tools or secrets reachable by the drafting model |
| Personal data exposure in replies or logs | Privacy breach | Data minimisation, redaction, hashing, access control |
| Hold queue forgotten | Genuine requests lost in practice | Hold age alerts and a Red review SLA |
| Thresholds drift as spam changes | Quality decay | Versioned configuration, monitoring, scheduled recalibration |

## 7. Review of your uploaded plan and design

### 7.1 What is already strong and is kept

- Separation of risk, priority and auto-reply.
- Explainable rules first, with reason codes and scoring version.
- Red held for review, never deleted; original score stored apart from the override.
- Modular monolith, background workers, PostgreSQL, optional Redis.
- Approved templates first and a safety gate before sending.
- Idempotent sends, outbox pattern, audit log and accessibility note.

### 7.2 Gaps found and how v2 closes them

| Gap in the first versions | Why it matters | How v2 addresses it |
|---|---|---|
| Weights are given but not concrete signal formulas or default values | Two developers would build different scorers | Plan 4.1 to 4.4 define every signal, its points and its cap |
| No guarantee that repetition alone cannot reach Red | The core brief rule could be broken by tuning | Invariant: frequency plus duplicate max 40; property test T03 |
| No hard rules for clearly malicious cases | A phishing link might only score Yellow | Hard rules H1 to H4 with minimum scores (Plan 4.4) |
| No handling of floods | Brief lists excessive duplicates as Red | Flood rule with canonical request (Plan 4.5) |
| No SLA or aging for the Red hold queue | Held genuine requests could wait forever | Red review SLA, alerts and a pinned held section (Plan 5, 7, 11) |
| One auto-reply per message | A customer who writes four times gets four replies | One acknowledgement per duplicate group (Plan 6.2) |
| Email loop protection is generic | Real mail systems need specific signals | Auto-Submitted and Precedence header checks, bounce and out-of-office rules (Plan 6.4) |
| Prompt injection and model data limits only briefly mentioned | Drafting model is an attack surface | Dedicated controls and test T23 (Arch 11) |
| No request state machine or effective-status rule | Override and release behaviour ambiguous | Lifecycle diagram and the effective status view (Arch 5) |
| No table definitions, indexes or event contracts | Slows implementation | PostgreSQL definitions, Redis keys and event catalogue (Arch 7 to 9) |
| API lacks examples and an error model | Frontend and backend drift | Request and response examples, RBAC matrix (Arch 10) |
| Calibration method not described | Thresholds cannot be justified | Golden dataset, shadow mode and review sampling (Plan 10, 11) |
| No customer correction path | Wrongly held customers have no recourse | Held items reviewed within SLA, optional appeal or "contact us" route (Plan 11) |
| Configuration changes unreviewed | A bad weight could break classification | Config validation, versioning and maker-checker publishing (Arch 14, test T29) |

## 8. Success metrics

Initial targets are *hypotheses*. Set real targets after a baseline period.

| Metric | Definition | Initial target |
|---|---|---|
| Spam precision | Confirmed spam among requests classified Red | Set after baseline; aim high |
| Spam recall | Confirmed spam caught as Red or Yellow | Set after baseline |
| False-positive rate | Genuine requests classified Red | Aim for as close to zero as practical; reviewed weekly |
| Override rate | Admin overrides divided by classified requests | Used as a drift signal, not a target |
| Time to first acknowledgement | Receipt to first reply | Seconds for eligible Green requests |
| Auto-reply edit or reject rate | Agent-edited or rejected auto-replies | Falling trend |
| Held-queue age | Time Red items wait for review | Within the Red review SLA |
| SLA compliance | Requests handled inside target | Tracked by priority level |

## 9. Assumptions and open questions

**Assumptions**
- Requests may arrive by web form, API and email; other channels can be added later.
- A customer identifier exists for many but not all senders.
- An approved set of response templates and a knowledge source can be prepared.
- Initial scoring uses rules; machine learning is added only after reviewed examples exist.

**Please confirm**
1. Which channels are in scope at launch?
2. Is customer identity verified, anonymous, or mixed?
3. Which categories count as sensitive (payment, refund, legal, security, safety)?
4. What response-time targets (SLA) exist by priority?
5. What languages must auto-replies support?
6. What data-retention period and region rules apply?
7. Is this embedded in an existing helpdesk, or a standalone system?
8. Who approves templates and knowledge articles?

## 10. Glossary

| Term | Meaning |
|---|---|
| Risk score | 0 to 100 measure of how suspicious a submission is |
| Colour | Green, Yellow or Red band derived from the score |
| Reason code | Short label explaining a contributing signal, such as `NEAR_DUPLICATE` |
| Hard rule | A rule that sets a minimum score regardless of the weighted sum |
| Flood rule | Rule that holds surplus near-identical copies while keeping the first request |
| Canonical request | The first or best request in a duplicate group, which stays in the queue |
| Priority | How soon a genuine request should be handled, separate from risk |
| Effective status | The colour currently in force: the latest admin override if any, else the current assessment |
| Safety gate | Final check that decides whether a reply may be sent automatically |
| Idempotency key | A unique token that makes a repeated operation produce only one result |
