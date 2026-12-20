# OpsDesk Round 2 Build Pack: Prompts, Development Plan, PPT Guide and Winning Strategy

**Team:** Travel Mate (Surendra, Sathish, Rishitha, Chibuike) · **Event:** VOYAGEHACK 4.0, Prototype Submission Round · **Deadline:** Thu 24 Dec 2026, 11:59 PM IST (we aim to submit Tue 22 Dec) · **Finale:** Fri 8 Jan 2027

**What this file contains**

| Part | Content |
|---|---|
| A | How to use the prompts with an AI coding assistant |
| B | **Master prompt** (paste at the start of every session) |
| C | **Task prompts T0 to T15** (new features, gap fixes and improvements, one prompt per task) |
| D | Development plan: priorities, order, owners and gates |
| E | PPT preparation guideline |
| F | Video guideline |
| G | Suggestions to win Round 2 and the Finale |
| H | Checklists and cut order |

> **Important:** the prompts below were written without seeing your code. That is why Task T0 asks the assistant to **inspect the repository first** and report what exists. Do not skip T0.

---

## Part A. How to use the prompts

1. **One task per session.** Paste the Master Prompt (Part B), then one Task Prompt (Part C). Do not paste several tasks at once; quality drops and changes become hard to review.
2. **Work on a branch** named `feature/<task-id>-<short-name>`, for example `feature/t1-checkin-lcd`. Open a pull request. Another team member reviews it before it is merged.
3. **Ask the assistant to show its plan before it edits.** Read the plan. If it is wrong, correct it first.
4. **Run the tests yourself** (`pytest opsdesk/backend/tests/ -v` and `cd opsdesk/frontend && npm test -- --run`). Never trust a claim of 'all tests pass' without running them.
5. **Open the app and look at the result.** Tests do not catch confusing screens.
6. **Understand every change you merge.** The brief says finalists are asked individually about the parts they built. If you cannot explain it, ask the assistant to explain it, then rewrite it in your own words in the pull request.
7. **Record AI use.** Add a line to `docs/AI_USAGE.md` for each task: tool used, what it did, what you reviewed or changed. The brief requires naming the AI tools and what they were used for.
8. **Commit under your own account.** Each member needs visible, real commits on GitHub.

---

## Part B. Master prompt (paste at the start of every session)

```text
You are a senior full-stack engineer helping Team Travel Mate finish the Round 2
prototype of OpsDesk, a ticketing platform for TBO's B2B travel operations
(VOYAGEHACK 4.0, topic "Zendesk Automation").

REPOSITORY
- Repo: Traveliq (opsdesk/backend = FastAPI + SQLAlchemy + Alembic, opsdesk/frontend =
  React 18 + TypeScript + Vite + Tailwind, opsdesk/seed = seed generator,
  opsdesk/scripts/measure_results.py, docs/).
- Backend modules: auth_access, conversations, data_access, insights, intake, intent,
  linkage, routing, sla, tickets. Tests: pytest (48) and Vitest (28). CI: GitHub Actions.
- Existing features: ticket state machine, TBOH grouping, linkage rules L1 (booking
  reference) and L2 (same requester within a time window), deterministic intent
  suggestion, Trip-Clock urgency routing, supplier side conversations with transfer
  review, four-state SLA with Save Window and simulation clock, escalate and return,
  Smart Intake Gate (repetition capped at yellow, flood recovery buffer), insights and
  backlog drafting, keyset streaming export, routing replay, five demo roles.

WHAT THE BRIEF REQUIRES (our checklist)
MVP-1 context-rich tickets with TBOH, check-in and LCD fields, linking, intent
suggestion, status flow, timeline. MVP-2 routing beyond FIFO with a visible reason and
five views (triage, my queue, by region, by intent, linked cases). MVP-3 side
conversations with explicit recipients that stay correct after transfer. MVP-4 SLA from
check-in or LCD, at-risk and breached flags, direct escalation to an Escalation Manager.
MVP-5 themes with sample tickets (AI help over linked history is a stretch).
MVP-6 export beyond 3,000 rows, near-real-time sync, archival and retention stance.
MVP-7 requester, agent, escalation manager and lead roles with strict agency isolation.
Also: empty, loading and error states, basic security, README, synthetic data only.

HARD RULES
1. Use synthetic data only. Never add real personal data. Never commit secrets.
2. Do not delete or weaken existing tests. All existing tests must still pass.
3. Every new endpoint needs role checks AND object-level (agency) isolation checks.
   A requester must never see another agency's data.
4. Everything must be explainable and deterministic: same input gives the same output.
   Show the reason, score or source for every suggestion. No black boxes.
5. Humans stay in charge. Suggestions are never applied or sent automatically.
6. No calls to external AI services. If you want a model, use a small open-source one
   behind a feature flag with a rule-based fallback, and list its licence.
7. New dependencies must have a licence that allows commercial use. List each one in
   docs/LICENSES.md. Prefer the standard library and packages already in use.
8. Database changes go through Alembic migrations. Keep SQLite working for the demo.
9. Every screen change needs loading, empty and error states, text plus icon (never
   colour alone), keyboard access and visible focus.
10. Be honest in code comments, UI text and docs. Do not write claims you cannot
    prove from our own scripts. Label estimates as estimates and simulations as
    simulations.
11. Keep changes small and focused. Follow the existing code style and folder layout.

WORKFLOW FOR EVERY TASK
1. Inspect the relevant code first. Do not assume names or structures.
2. Reply with a short plan: files you will touch, new files, migrations, risks.
   Wait for my confirmation if anything is unclear.
3. Write or update tests first for the new behaviour, then implement.
4. Run backend and frontend tests and fix failures.
5. Update docs (README section, docs/, DEMO_SCRIPT.md) and docs/AI_USAGE.md.
6. Finish with: files changed, how to run and see it, test results (real output),
   assumptions, known limitations. Suggest a conventional commit message.
```

---

## Part C. Task prompts

Priority key: **A** = named in the brief (must), **B** = differentiator (should), **C** = stretch (could).

### T0 (A). Audit and gap report

```text
Do not change any code yet. Audit the repository against the checklist in the master
prompt and produce docs/ROUND2_AUDIT.md containing:
1. A table: each brief requirement (MVP-1 to MVP-7 and the technical expectations),
   status (Done / Partial / Missing), the file or screen that proves it, and notes.
2. Specifically verify and report: (a) check-in and LCD fields exist and drive urgency
   and SLA; (b) the five queue views exist; (c) an Escalation Manager role or queue exists
   (or what plays that role); (d) near-real-time refresh; (e) archival and retention;
   (f) any "AI help over linked history"; (g) empty, loading and error states on every
   main screen; (h) role checks and agency isolation on every endpoint (list any
   endpoint without them); (i) secrets or credentials in the repository history or files.
3. A list of claims in README.md, DEMO_SCRIPT.md and PRESENTATION_DECK_OUTLINE.md that
   cannot be proven by our own scripts (for example daily request volumes, percentage
   cost reductions, coverage claims). Quote each claim and its file.
4. How to start backend and frontend locally and the exact test commands.
Be factual. If something is unclear, say so instead of guessing.
```

**Acceptance:** `docs/ROUND2_AUDIT.md` exists, every row has evidence, and the team agrees on the gap list.

### T1 (A). Check-in and LCD fields driving urgency and SLA

```text
Add check-in and LCD (a travel deadline date; we treat it as the last cancellation
date, configurable label) to tickets and make urgency and SLA use them.

SPEC
- Add nullable datetime fields check_in_at and lcd_at to tickets (Alembic migration,
  API schemas, validation). Keep the existing departure field working.
- Define next_deadline = the earliest of departure, check_in_at and lcd_at that is not
  in the past; if all provided dates are in the past, treat hours_to_deadline as 0.
  Return which field produced it (for example "LCD in 5h").
- Urgency: keep the existing Trip-Clock formula but compute hours from next_deadline.
- SLA window: keep the existing priority base windows; if a deadline exists, shorten
  the window using these defaults (put them in config): under 24h x0.25, under 72h
  x0.5, under 7 days x0.75, otherwise x1; minimum 30 minutes. Keep the four SLA states
  and the simulation clock working.
- UI: create-ticket form gets two date-time inputs (optional, validated); ticket detail
  shows Check-in, LCD and a line "Next deadline: LCD in 5h"; queue rows show the next
  deadline; the urgency or SLA badge has a tooltip explaining why.
- Seed: add tickets with deadlines under 24h, under 72h, under 7 days, none, and a
  past LCD, across regions and priorities.
TESTS (write first): table-driven unit tests for next_deadline and the SLA multiplier
including boundaries (exactly 24h, 72h, 7 days), past dates, missing dates, time zones
(store UTC); API validation tests; one frontend test for the form and badge.
DOCS: README section "SLA and urgency rules" with the table above and the assumption
about LCD.
```

**Acceptance:** the demo shows a ticket whose urgency and SLA change because of check-in or LCD.

### T2 (B). Workload-aware routing

```text
Make routing distribute tickets by each agent's current workload, not only availability.

SPEC
- Add capacity (max open tickets) per agent, default 8, in config and editable in seed.
- current_load = number of the agent's open tickets (statuses that are not resolved or
  closed). Add load_ratio = current_load / capacity.
- Eligibility: agent is available and load_ratio < 1. If nobody is eligible, keep the
  ticket in triage with the reason "No agent under capacity in region" (emergency
  tickets may fall back to the least loaded agent in any region, and say so).
- Score: keep the existing region, skills and Trip-Clock logic; add a configurable
  workload term (for example free_capacity = 1 - load_ratio, weight 20). Ties go to
  the lower load, then the lower agent id so results are repeatable.
- The stored routing reason must include the load, for example "Routed to Asha:
  region match, online, load 2 of 8, refund skill".
- Lead dashboard: a "Team workload" widget (agent, open tickets, capacity, a bar with
  a text label such as "2 of 8").
- Replay: extend the routing replay to compare (1) first in first out, (2) availability
  only, (3) OpsDesk with workload. Report SLA breaches, average wait, maximum agent load
  and the spread of load (standard deviation).
TESTS: deterministic routing cases (equal scores, one agent at capacity, nobody
available, emergency fallback); replay reproducibility with a fixed seed.
```

**Acceptance:** the routing reason shows the load, and the replay shows a fairer spread of load.

### T3 (B). Similar-ticket search engine (powers T4, T5 and T6)

```text
Build one reusable, explainable similarity module in opsdesk/backend/app/similarity/.

SPEC
- Normalise text: lowercase; strip punctuation; replace booking references, PNR-like
  codes, dates, amounts and emails with tokens; remove stop words.
- Add a small domain synonym map in a config file (for example refund / money back /
  reimbursement; voucher / confirmation; cancel / cancellation; double charge / charged
  twice). Expand tokens with it so different wording can match.
- Index: scikit-learn TfidfVectorizer (word 1 to 2 grams, sublinear tf) over ticket
  subject plus description, cosine similarity. Build in memory at startup and update
  when tickets are created or resolved. Optional flag SIMILARITY_BACKEND=embedding that
  uses a small open-source sentence-embedding model if installed; default is tfidf and
  everything must work without the model. List licences in docs/LICENSES.md.
- API: GET /tickets/{id}/similar?limit=5 returns items with ticket_id, score (0 to 1),
  relation, and reasons (top shared terms or synonyms). Relations: "duplicate_candidate"
  (score at or above a configurable threshold, default 0.80), "related" (default 0.60 to
  0.79), "resolved_example" (resolved tickets with a resolution note).
- Privacy: a requester can never call this endpoint. For staff, results from OTHER
  agencies are shown as "related issue (other agency)" with only ticket id, intent,
  status and the score; never the text or the agency's data. Never link across agencies.
- Config: thresholds, synonym file path, backend choice. Document that thresholds are
  tuned on our own seed data.
TESTS (write first): paraphrased duplicates match (for example "refund not received
yet" and "money back still pending for cancelled booking"); hard negatives do not (a
refund query versus a voucher query); cross-agency visibility rules; determinism;
the module works with no ML model installed.
EVALUATION: add a labelled set (at least 40 pairs including 15 hard negatives) and a
script that reports precision and recall at the default thresholds. Say honestly that
the pairs were written by the team.
```

**Acceptance:** `similar` returns sensible results with visible reasons, and the evaluation script runs.

### T4 (B). Duplicate ticket detection (uses T3)

```text
Use the similarity module to detect duplicates, including different wording and
different agencies, without ever merging automatically.

SPEC
- On ticket create (and on demand), compute duplicate_candidates for the ticket.
- Ticket detail: a "Possible duplicates" card listing candidates with score, reasons,
  status and agency label ("same agency" or "other agency" per the privacy rule).
  Actions for agents: "Link as duplicate" (same agency only; creates a link with a
  timeline entry and respects the existing one-acknowledgement-per-group rule),
  "Related, not duplicate" (stores feedback), "Dismiss".
- Cross-agency matches appear only as "related issue" for staff, never as a link.
- Queue rows show a small "Possible duplicate" badge with text and icon.
- Record agent decisions so the evaluation can report how often suggestions were
  accepted.
TESTS: link and dismiss flows; permission tests (requester cannot see candidates;
agent cannot link across agencies); frontend card and badge tests.
```

### T5 (B). Knowledge-based suggestions from resolved tickets (uses T3)

```text
Recommend solutions from previously resolved tickets.

SPEC
- Ensure resolved tickets can store a short resolution_note (add to the model and to
  the resolve action; the note is required when resolving; migration; seed with
  realistic synthetic notes for each intent).
- GET /tickets/{id}/suggested-solutions returns up to 3 resolved examples: ticket id,
  date resolved, similarity score, intent, resolution_note excerpt, and why it matched.
  Prefer the same intent; exclude tickets from other agencies' private text (show only
  the resolution_note, which must be written without personal data, and the ticket id).
- UI: a "Suggested solutions" card on ticket detail with an expandable view of the
  source ticket and a "Copy to note" action. Show "No similar resolved cases yet" when
  empty.
- Never auto-apply a solution. Label as "Suggestion from resolved cases".
TESTS: ranking, empty state, resolution_note required on resolve, cross-agency rule.
```

### T6 (B). Response recommendations (uses T3)

```text
Suggest replies to the agent, grounded in approved templates and past resolved cases.

SPEC
- Add or reuse a templates table (id, intent, title, body with placeholders such as
  {customer_name}, {request_id}, {booking_ref}); seed 2 to 3 approved templates per main
  intent.
- GET /tickets/{id}/suggested-replies returns up to 3 drafts. Each draft has: source
  ("template" or "resolved case"), source id, filled text, and checks.
- Fill placeholders from ticket fields only. Never include information that is not in
  the ticket or the source.
- Safety checks on every draft: no claim that an action was completed (for example
  "refund has been processed") unless the ticket data contains that fact; no personal
  data beyond the ticket; no external links except approved domains. Drafts that fail
  a check are shown as blocked with the reason.
- UI: a "Suggested replies" card with Insert into draft (editable), the source, and the
  check results. The agent must click Send. Nothing is ever sent automatically.
TESTS: placeholder filling, blocked claims, source labelling, no auto-send.
```

### T7 (B). "Story so far" summary from linked tickets

```text
Add an explainable summary of a case using its linked history (our version of "AI help
over linked history"). Do not use a language model.

SPEC
- GET /tickets/{id}/story builds a summary from stored data only, with a template:
  number of related contacts, channels, date range, intent, current status, last
  contact, whether a supplier thread is active, escalation status, and next deadline.
- Return both the sentence summary and the list of source ticket ids and fields used.
- UI: a "Story so far" panel at the top of ticket detail with a "Show sources" toggle.
TESTS: exact expected text for fixed fixtures; nothing is stated that is not in the
data; works with no linked tickets.
```

### T8 (A). Near-real-time refresh

```text
Add polling-based near-real-time updates to the queues and the lead dashboard.

SPEC
- Backend: support an updated_since parameter or a lightweight /changes endpoint that
  returns the count and ids of tickets changed since a timestamp, with role and agency
  checks.
- Frontend: a usePolling hook (default 8 seconds, configurable) that pauses when the
  browser tab is hidden and resumes on focus; shows "N new or updated" and a Refresh
  button instead of moving rows under the user's cursor; keeps scroll and selection.
- Document in docs/scaling.md the production path: webhooks or server-sent events,
  change data capture, and a read replica.
TESTS: backend changes endpoint; frontend hook tests with fake timers.
```

### T9 (A). Archival and retention

```text
Add an archival job and a written retention stance.

SPEC
- Config: ARCHIVE_AFTER_DAYS (default 90). Closed tickets older than that move to an
  archive table (or are flagged archived) and leave the hot queues.
- Archived tickets stay searchable by TBOH and ticket reference for staff
  (include_archived=true) and remain exportable. Nothing is deleted in the demo.
- Admin-only action "Run archive now" with a result summary (count moved) and an audit
  entry; also runnable as a script.
- Write docs/RETENTION.md: what is archived, when, who can see it, what would change in
  production (cold storage, deletion policy to be set by the business).
- Seed some old closed tickets.
TESTS: age boundary, search with and without archived, permissions, audit entry.
```

### T10 (A). Escalation Manager role and the five queue views

```text
Using docs/ROUND2_AUDIT.md, make sure these brief items clearly exist, adding only
what is missing and without breaking existing roles or tests.

1. A visible "Escalation Manager" role (or an explicit, documented mapping from an
   existing role such as the duty lead) with an Escalation queue page, the ability to
   work and return escalated tickets, and the escalate action recorded on the timeline.
2. Five views: Triage (unassigned), My queue, By region, By intent, Linked cases.
   Use tabs or filters; keep priority-then-urgency ordering.
3. Object-level isolation tests for requesters on every list and detail endpoint.
Update the demo accounts table in the README if a role is added.
TESTS: role permissions, view contents, isolation.
```

### T11 (C, optional). Sentiment flag

```text
Add a simple, explainable frustration flag. Do not use external AI services.

SPEC
- Rule-based score 0 to 100 from: negative words and phrases (config lexicon), strong
  punctuation, all capitals, repeated contacts about the same booking, and words
  indicating urgency or complaints. Output a label (neutral, frustrated, very
  frustrated) and the list of indicators that fired.
- UI: a flag with text and icon on queue rows and ticket detail, with the indicators
  visible on hover or expand. The agent can dismiss the flag (recorded).
- The flag never changes priority or routing automatically; it only draws attention.
- Document limitations: English-only lexicon, can be wrong, the agent decides.
TESTS: examples for each label, no false flag on neutral text, dismissal recorded.
```

### T12 (C, optional). Root-cause "possible factors"

```text
Extend insights with possible factors behind recurring problems. Present them as
correlations, not proven causes.

SPEC
- For each recurring theme in the chosen window (for example the last 7 days), compute
  which attributes are over-represented compared with all tickets: supplier, channel,
  region, agency tier, intent, hour of day. Use a transparent ratio (share within theme
  divided by overall share) and require a minimum number of tickets (default 5).
- UI: on the Insights page, for each theme show "Possible factors" with counts and the
  ratio in words (for example "72% involve Supplier X, versus 20% overall"), sample
  tickets, and the label "Correlation, not proven cause". Include the factors in the
  drafted backlog item.
- Seed data must contain realistic synthetic patterns to show this.
TESTS: ratio and minimum-support logic, label present, empty state.
```

### T13 (A). Seed data v2, measurement script and results

```text
Update seed data and measurements for the new features. Keep results honest.

SPEC
- Seed v2 must include: check-in and LCD tickets at all distances; paraphrased
  duplicate pairs (same agency and other agencies) and hard negatives; resolved tickets
  with resolution notes; approved templates; agents with different loads; old closed
  tickets for archival; (if built) frustrated messages and a recurring-theme pattern.
- Extend opsdesk/scripts/measure_results.py to report: linking accuracy, intent
  accuracy, routing replay (FIFO, availability only, workload-aware), load spread,
  similarity precision and recall on the labelled pairs, suggestion coverage (share of
  tickets with at least one suggested solution), export throughput, and the test counts.
- Update docs/MEASURED_RESULTS.md with date, command, dataset description and a clear
  caveat: synthetic data created by the team; results show the logic works and are not
  predictions for TBO.
- Remove any figure that the script does not produce.
```

### T14 (A). Hosting the backend and a health check

```text
Make the live demo work end to end.

SPEC
- Add a /health endpoint (no auth, no data) and a deployment recipe for one free or
  low-cost host (Render, Railway or similar): Dockerfile or Procfile, required environment
  variables (JWT secret, CORS origins, database path, SEED_ON_START), and the front end's
  VITE_API_BASE_URL on Vercel.
- Seed the database automatically on start when SEED_ON_START is true, because SQLite
  on a free host may reset its disk. Seeding must be deterministic and fast.
- Handle cold starts: show a friendly "waking up the server" message in the UI when the
  first request is slow.
- Write docs/DEPLOY.md with the exact steps and a troubleshooting list.
- Do not commit secrets. Use environment variables only.
TESTS: health endpoint test; a script that signs in with each demo role against a given
base URL and checks one endpoint.
```

### T15 (A). README, AI usage note, licences, claims and quality pass

```text
Prepare the repository for judges.

1. README: put a "Judge quick start" first (live link, one-click demo logins, a 5-step
   tour, local run in 3 commands). Keep the feature checklist mapped to the brief.
   State assumptions: synthetic data, simulated channels and clock, demo authentication,
   rule-based intent (state the measured accuracy), SLA numbers are our own assumptions,
   what LCD means in our model, TBOH format.
2. Remove or rewrite every unprovable claim found in T0 (daily volumes, vendor price
   comparisons, "100% coverage", "guarantee", "0% false"). Replace with measured, labelled
   statements that point to docs/MEASURED_RESULTS.md.
3. docs/AI_USAGE.md: a table of AI tools used, the task, what the humans reviewed or
   changed. (Team fills in the facts; the assistant only creates the template.)
4. docs/LICENSES.md: generate the list of Python and npm dependencies with licences and
   flag any that do not allow commercial use.
5. Quality pass: empty, loading and error states on every main screen; keyboard focus;
   text plus icon for status; run a secrets scan; run pip-audit and npm audit and list
   findings; ensure the demo password is documented as demo-only.
Report anything you could not verify.
```

---

## Part D. Development plan

### D1. Priorities

| Tier | Tasks | Why |
|---|---|---|
| **A: named in the brief (must)** | T0 audit, T1 check-in and LCD, T8 refresh, T9 archival, T10 roles and views, T13 seed and measurements, T14 hosting, T15 README and quality | Judges check these against the brief; missing items cost the most |
| **B: differentiators (should)** | T2 workload routing, T3 similar-ticket engine, T4 duplicates, T7 Story so far, then T5 solutions and T6 replies | Make us different; T3 powers T4, T5 and T6 |
| **C: stretch (could)** | T11 sentiment flag, T12 possible factors | Only if Tier A and B are done and tested |

**Rule:** do not start a Tier B task until T0, T1 and T14 are merged. A working live link and the brief's own items beat any new feature.

### D2. Order, owners and gates

Owners are suggestions based on GitHub activity; swap them to fit your skills. Each member must still have at least 5 meaningful merged commits by Fri 18 Dec.

| Day | Date | Work | Suggested owner |
|---|---|---|---|
| 1 | Thu 10 Dec | **T0 audit**; board, Drive, claims list | Sathish (with the assistant), Rishitha, Surendra |
| 2 | Fri 11 Dec | **T1** check-in and LCD: backend, form and tests; seed | Sathish, Chibuike, Rishitha, Surendra |
| 3 | Sat 12 Dec | Finish **T1**; decide host. **Gate G1** | All |
| 4 | Sun 13 Dec | **T14** live backend and health check | Sathish, Chibuike; Surendra tests on a phone |
| 5 | Mon 14 Dec | **T2** workload routing; **T8** refresh; **T9** archival | Sathish; Chibuike; Rishitha (tests and docs) |
| 6 | Tue 15 Dec | **T3** similarity engine and labelled pairs | Sathish and Rishitha; Surendra writes the pairs |
| 7 | Wed 16 Dec | **T4** duplicates card; **T7** Story so far; **T10** roles and views. **Gate G2** | Chibuike, Sathish, Rishitha |
| 8 | Thu 17 Dec | **T5** and **T6** if time; **T13** seed and measurements; claims audit | Chibuike, Sathish, Rishitha |
| 9 | Fri 18 Dec | **T15**; freeze at 6:00 PM; release tag. **Gate G3** | All |
| 10 to 12 | 19 to 21 Dec | Deck, video, ZIP, final tests (Parts E and F) | Surendra leads; all support |
| 13 | Tue 22 Dec | **Submit** | All four on a call |
| 14 to 15 | 23 to 24 Dec | Buffer | Emergencies only |

**Gate G2 (Wed 16 Dec) is the checkpoint that matters most:** all Tier A items work on the live app, T2 and T3 are merged. If G2 fails, drop T5, T6, T11 and T12 immediately and mark them as planned.

### D3. What 'done' means for every task
Merged after review, tests written and passing (real output), working on the live app, empty, loading and error states present, role and agency checks in place, docs and AI usage updated, seed data demonstrates it, and a screenshot saved to Drive.

### D4. Improving existing features (quick wins)

| Existing feature | Improvement |
|---|---|
| Linkage (L1, L2) | Add similarity as a third, softer rule (T3, T4); show why two tickets are linked |
| Intent suggestion (60 percent) | Add the synonym map from T3 to raise matching of different wording; re-measure and report the new number honestly |
| Routing and replay | Add workload (T2); replay now compares three strategies |
| Save Window and SLA | Now driven by check-in and LCD (T1); tooltip explains why |
| Smart Intake | Keep invariants; add a visible 'why' for every colour; sentiment flag only as an attention marker (T11) |
| Insights | Possible factors (T12) and a backlog draft that includes them |
| Export | Keep keyset streaming; show the row count and time on screen; document the realtime plan |
| Demo experience | Add a 'Demo guide' panel on the sign-in page: five steps with a link per role, and an admin 'Reset demo data' button |
| Accessibility and states | Complete pass in T15 |

---

## Part E. PPT preparation guideline

### E1. What the deck must do
The deck is your **official Round 2 submission**. Judges may read it without you present, so it must stand alone, tell the story, and prove every claim. The submission must clearly explain the solution and show how it aligns with the project objectives.

**Format:** exactly **10 slides**, 16:9, saved as **PPTX and PDF** (the PDF keeps fonts and layout on any computer). The form accepts PDF or PPTX.

### E2. Slide-by-slide map

| # | Headline (a full sentence) | Must show | Evidence |
|---|---|---|---|
| 1 | OpsDesk: a working ticketing platform built around TBO's travel desk | Title, team, live link, repository link | Links that work |
| 2 | Today's ticketing fails TBO in six ways, and our core question is cost and complexity | The six problems and the brief's core question | Brief's own wording |
| 3 | Every must-have in the brief is covered, and here is where to see it | MVP-1 to MVP-7 table with status | Real screen names |
| 4 | One application, five stages, an implemented stack | Architecture flow and stack | Repository folders |
| 5 | Agents see the whole story: links, similar cases, suggested solutions and replies | Linked tickets, possible duplicates, Story so far, suggestions (T3 to T7) | Real screenshot with numbered callouts |
| 6 | Work is routed by urgency and workload, not arrival order | Check-in and LCD urgency, workload-aware routing, reason shown | Screenshot; replay result |
| 7 | Supplier conversations stay safe when a ticket moves | Thread isolation and Transfer Review | Screenshot |
| 8 | Deadlines warn early and intake never loses a genuine customer | Four-state SLA, Save Window, escalation, Smart Intake | Screenshot |
| 9 | Insights and exports scale, and every number is measured | Themes and possible factors, streaming export, results table with caveat | Script and command names |
| 10 | What is built, what is next, how we used AI, and who we are | Built, in progress, planned, AI tools, team | README and AI usage file |

If a feature is not finished, **move it to slide 10 as planned**. Never show it as built.

### E3. Design rules
- **One message per slide.** The headline states the conclusion, not a topic.
- **Less text, bigger text.** Aim for body text of 16 pt or more and about 45 words or fewer per slide. (Our current deck uses small text in places; increase it where possible.)
- **Real screenshots** from the live app with synthetic data, same browser zoom, annotated with numbered callouts. Label any mock-up 'illustrative'.
- **Same theme as Round 1:** navy, teal, Poppins, white cards. Keep contrast high and never use colour alone for meaning.
- **Every number needs a source** in a small footnote: 'our script, synthetic data, date'.
- **No animations.** Page numbers on every slide. Alt text on images.
- **Speaker notes:** 60 to 90 words per slide, used for the video and the finale.

### E4. How to build it
1. Start from the Round 2 deck file we prepared; replace illustrative panels with real screenshots as features land (from Day 9).
2. Update status labels honestly when a feature changes from 'in progress' to 'built'.
3. Trim text last; a judge should grasp each slide in 10 seconds.
4. Proof: spell check, claims audit, number check against `MEASURED_RESULTS.md`.
5. Open it on a different computer and on a phone; export the PDF; compare.

### E5. Common mistakes
Too much text; illustrative images that look real; numbers without sources; features shown that are not built; different names or numbers in the deck, README and video; links that do not open; a final slide that is only 'Thank you'.

### E6. Final deck checklist
- [ ] 10 slides, PPTX and PDF both exported.
- [ ] Links open (live app, repository) from a private window.
- [ ] Every screenshot is current.
- [ ] Every number matches `docs/MEASURED_RESULTS.md`.
- [ ] Built, in progress and planned are clearly separated.
- [ ] AI tools, licences and assumptions mentioned.
- [ ] Speaker notes written.

---

## Part F. Video guideline

- **Length:** 3 to 5 minutes, MP4, 1080p. The form marks the video optional; we will submit one.
- **Structure:** problem (20 s), idea with slides (60 s), live prototype (about 2 minutes: linking and similar cases, urgency and workload, supplier transfer, Save Window and escalation, Smart Intake, export), results with limits (30 s), close (15 s).
- **Recording:** browser at about 125 percent, notifications off, seeded data reset, one clean take per step, readable cursor.
- **Voice:** one clear narrator (Surendra), short sentences, slow pace. Say 'in our test data' with every number.
- **Edit:** captions on, trim silence, no music louder than the voice, check the file size and that it plays on a phone.
- **Match the deck:** same names, same numbers, same status labels.

---

## Part G. Suggestions to win Round 2 and the Finale

### G1. Winning Round 2: the first five minutes
A judge will likely open the repository, click the live link, watch the video and skim the deck. Make each one effortless.

| First look | Make it great |
|---|---|
| Repository | Public; 'Judge quick start' at the top of the README; visible commits from all four members; release tag matching the deck |
| Live link | Opens fast, one-click sign-in, seeded data, a Demo guide panel, no empty screens |
| Video | Starts with the problem in 20 seconds; real screens; honest limits |
| Deck | Real screenshots, brief alignment slide, built versus planned |

### G2. What separates a top team from a good one
1. **Everything in the brief, clearly shown.** Check-in and LCD, five views, escalation manager, refresh, archival, README, AI tools note.
2. **A reliable demo.** A working backend, a health check, a reset button, and a backup recording.
3. **Honesty.** A slide and a README section that say exactly what is simulated, what is estimated and what is not built. Honest limits build trust; inflated claims destroy it.
4. **Evidence.** Reproducible scripts, a dated results file, tests that pass.
5. **A clear story.** One refund raised three times, followed from first contact to closure.
6. **Every member can explain their part.** This is asked individually at the finale.
7. **Business thinking.** Show how OpsDesk answers the brief's cost question: one built-in system rather than paid add-ons. Present time and cost benefits as hypotheses to test in a pilot, not as facts.

### G3. Preparing for the Finale (Fri 8 Jan 2027, 10:00 AM to 6:00 PM IST)
Teams present to TBO's leadership. The finale format is not published, so prepare three versions.

| Version | Use |
|---|---|
| 3 minutes | Elevator pitch plus one live moment |
| 5 minutes | Slides summary plus the five journeys, quickly |
| 7 minutes | Full walkthrough with Smart Intake, replay and results |

- **Roles:** one presenter, one person driving the demo, and two who prepare answers. Everyone knows the whole system.
- **Reliability:** an offline copy of the app, a recorded backup, a mobile hotspot, tested logins, and a one-click data reset.
- **Rehearse three times** with a timer and a friendly mock jury that asks hard questions.
- **Individual questions:** each member prepares five questions about their own part, one limitation and one improvement.
- **Finalists may get interview opportunities** (the Unstop page mentions internship interviews and pre-placement interviews, subject to terms). Each member should prepare a 30-second introduction and have a CV ready.
- **Ask for feedback** at the end; it shows maturity.

### G4. Question bank (practise short, honest answers)

| Question | Answer guidance |
|---|---|
| Are your numbers real? | Real outputs of our scripts on synthetic data and our assumptions; they show the logic works, not results at TBO |
| What is simulated? | Data, channels, clock, agent availability, authentication |
| What is not built? | Real email and WhatsApp connectors, reservation webhooks, a real identity provider |
| How does duplicate detection work? | Text similarity with a domain synonym map; shows the reason; agents confirm; never merges automatically; cross-agency matches never expose data |
| Why not use a large language model? | Rules and simple similarity are explainable, cheap, fast and easy to audit; a model could be added behind a flag later |
| How accurate is intent suggestion? | State the measured number and say agents can always change it |
| How does workload balancing work? | Capacity per agent, load shown in the routing reason, ties broken predictably |
| How is this different from Zendesk plus apps? | Linking, travel-date urgency and safe transfers are built in; we do not claim Zendesk cannot be configured |
| How does it scale? | Keyset streaming, PostgreSQL plan, read replica, background exports, webhooks (see the scaling document) |
| Which parts did AI tools write? | Name the tools and tasks from `docs/AI_USAGE.md`; say that each member can explain their own code |
| What would you do with two more weeks? | Real connectors, pilot with real tickets, measure time saved, improve intent with reviewed examples |
| How would you roll this out at TBO? | Pilot with one desk, shadow mode first, measure, then expand |
| What happens if a suggestion is wrong? | The agent sees the reason and score, overrides it, and the override is recorded |
| How do you protect agency data? | Role checks and agency isolation on every endpoint, tested; synthetic data only |

### G5. Things to avoid
Last-minute features after the freeze; claims that cannot be proved; vendor price comparisons with different units; a private repository; a live link that sleeps without warning; inconsistent numbers across deck, README and video; one member presenting everything while the others cannot answer questions.

---

## Part H. Checklists

### H1. Round 2 submission (Tue 22 Dec)
- [ ] Repository public; tagged release; README quick start works from a fresh clone.
- [ ] Live link works from a phone on mobile data; all five demo logins work.
- [ ] Deck: 10 slides, PPTX and PDF, real screenshots, honest status labels.
- [ ] Video: MP4, 3 to 5 minutes, plays on a phone.
- [ ] ZIP: project overview, measured results, scaling and retention, assumptions, AI usage, licences, research brief, diagrams, demo script, test screenshot.
- [ ] All four members visible on GitHub.
- [ ] Correct problem statement selected; one person submits; confirmation saved.

### H2. Cut order if time runs short (cut from the top)
1. T12 possible factors, then T11 sentiment flag.
2. T6 suggested replies, then T5 suggested solutions (mark as planned).
3. T9 archival job (keep the written retention stance).
4. T8 refresh (keep a Refresh button and say real-time sync is planned).
5. **Never cut:** T0, T1, T14, T15, T10, a working live link, an honest README, the deck, the video.

### H3. Daily team habits (from the day-by-day plan)
Daily 15-minute stand-up; proof link by 9 PM; two-miss rule; one owner per task; another member reviews every pull request; no new features after Fri 18 Dec, 6:00 PM.

**Final reminder:** judges reward a working demo, a clear README, honest claims and a team that understands its own work. Finish the brief's items first, add the differentiators second, and keep everything provable.
