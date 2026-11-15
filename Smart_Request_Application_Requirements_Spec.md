# Smart Request Classification, Prioritization & Auto-Reply System

## Application Requirements Specification: Features, Pages, Components, Buttons and End-to-End Flows

**Purpose:** a developer-ready specification for building the web application. It lists every feature (essential and innovative), every page, every reusable component, every button and icon, and the end-to-end flow behind each.

**Companion documents:** `Smart_Request_Requirements_Analysis.md`, `Smart_Request_Implementation_Plan_v2.md` (scoring and test IDs T01 to T30) and `Smart_Request_Architecture_Design_v2.md` (data model and API).

**Assumption:** this specification is for the Smart Request Classification, Prioritization & Auto-Reply web application. If it is for a different product, the page and component structure still applies; only the data fields change.

> All numbers (limits, thresholds, sizes, timings) are **initial defaults** for design and are tuned later. None is a validated result.

---

## 0. Conventions

| Item | Meaning |
|---|---|
| **Roles** | `CUS` customer, `AGT` agent, `LEAD` team lead, `ADM` administrator |
| **Priority** | `MUST` required for the brief, `SHOULD` strongly recommended, `COULD` optional |
| **Release** | `MVP` first release, `R2` second, `R3` third |
| **IDs** | Features `E` (essential) and `I` (innovation); pages `P`; components `C`; flows `FL`; acceptance `AC` |
| **Technology assumption** | React with TypeScript, Tailwind CSS, Lucide icons, REST API as in the Architecture Design section 10, live updates by polling every 5 seconds (or server-sent events later) |
| **Icon names** | [Lucide](https://lucide.dev) names in `code` style, for example `check-circle-2` |

---

## 1. Features

### 1.1 Essential features (from the brief)

| ID | Feature | Priority | Release | Main pages |
|---|---|---|---|---|
| E1 | Colour classification: Green (normal), Yellow (needs review), Red (high risk or suspected spam) | MUST | MVP | P06, P07, P09 |
| E2 | Risk score 0 to 100 with reason codes; thresholds 0 to 30, 31 to 69, 70 to 100 | MUST | MVP | P06, P07, P15 |
| E3 | Rate limiting per user and IP, with friendly retry messages | MUST | MVP | P02, P15 |
| E4 | Duplicate and near-duplicate detection, link and merge | MUST | MVP | P07, P11 |
| E5 | Repeated-submission monitoring (counts by window) | MUST | MVP | P06, P07 |
| E6 | Automated spam detection (content, behaviour, account signals, hard rules) | MUST | MVP | P07, P12, P15 |
| E7 | Request history with timestamps | MUST | MVP | P07, P04 |
| E8 | Admin override, release, mark spam and restore, each with a reason | MUST | MVP | P07, P08, P09 |
| E9 | Priority engine separate from risk; priority-based sorting | MUST | MVP | P05, P06 |
| E10 | Dashboard list: customer, details, timestamp, submission count, score, colour, priority, actions | MUST | MVP | P06 |
| E11 | Red requests are held or flagged, never auto-deleted | MUST | MVP | P09 |
| E12 | Smart auto-reply: acknowledgement, clarification, handoff, safety gate, kill switch | MUST | MVP | P10, P13, P14 |
| E13 | Audit trail for every score, override and reply | MUST | MVP | P19 |
| E14 | Role-based access and customer data isolation | MUST | MVP | all |
| E15 | Request submission form with validation and a reference number | MUST | MVP | P02 |
| E16 | Analytics on quality, workload and response time | SHOULD | R2 | P18 |

### 1.2 Innovation features (our differentiators)

Each innovation extends an essential feature and makes the system easier to trust, faster to operate or safer.

| ID | Innovation | Builds on | Value | Priority | Release | Pages |
|---|---|---|---|---|---|---|
| I1 | **Score Waterfall ("Why this colour?")**: a visual breakdown of every signal and group, with points and caps | E2 | Staff trust and quick decisions | MUST | MVP | P07, P09 |
| I2 | **Red Guard badges**: shows that repetition alone cannot reach Red, and which hard rule fired | E4, E6 | Fairness made visible | SHOULD | MVP | P07 |
| I3 | **Duplicate Groups with a canonical request**: surplus copies are held under one visible request | E4, E11 | Genuine issue never lost | MUST | MVP | P07, P11 |
| I4 | **Urgent-review lane**: Yellow items at priority P1 are surfaced, not hidden by their colour | E9 | Urgent genuine work seen first | SHOULD | MVP | P05, P06 |
| I5 | **Held-age timers and review SLA** | E11 | Held requests are never forgotten | MUST | MVP | P05, P09 |
| I6 | **Triage Mode**: keyboard-first, one request at a time with one-key decisions and undo | E8 | Fast review of large volumes | SHOULD | R2 | P08 |
| I7 | **Safety Gate checklist**: shows each reply check as pass or fail before sending | E12 | Safe automation | MUST | MVP | P07, P10 |
| I8 | **Reply source card ("Why this reply?")**: template or article, version and source | E12 | Grounded, auditable replies | SHOULD | R2 | P07, P10 |
| I9 | **One acknowledgement per duplicate group** | E12, E4 | No reply spam to customers | MUST | MVP | P07, P13 |
| I10 | **Shadow-mode comparison**: what the system would have sent versus what agents sent | E12 | Safe rollout | SHOULD | R2 | P13 |
| I11 | **What-if Simulator**: replay recent requests under a draft configuration and see colour changes | E2 | Tune safely before publishing | SHOULD | R2 | P15 |
| I12 | **Calibration Lab**: golden dataset metrics, confusion matrix, drift | E2 | Evidence-based thresholds | COULD | R3 | P16 |
| I13 | **Spam Campaign Radar**: clusters of near-identical content across customers, with bulk actions | E4, E6 | Handle coordinated spam in one click | COULD | R3 | P12 |
| I14 | **Customer transparency page**: neutral status and a "contact support" route | E7 | Wrongly held customers can reach us | SHOULD | R2 | P03, P04 |
| I15 | **Config maker-checker with diff**: second approver and rollback | E2 | Prevents unsafe changes | SHOULD | R2 | P15 |

---

## 2. Application map

### 2.1 Page list

| ID | Page | Route | Roles | Release |
|---|---|---|---|---|
| P01 | Login | `/login` | All | MVP |
| P02 | Submit Request | `/submit`, `/submit/received/:ref` | CUS (public) | MVP |
| P03 | My Requests | `/my/requests` | CUS | R2 |
| P04 | My Request Thread | `/my/requests/:ref` | CUS | R2 |
| P05 | Overview Dashboard | `/workbench` | AGT, LEAD, ADM | MVP |
| P06 | Request List | `/workbench/requests` | AGT, LEAD, ADM | MVP |
| P07 | Request Detail | `/workbench/requests/:id` | AGT, LEAD, ADM | MVP |
| P08 | Triage Mode | `/workbench/triage` | LEAD, ADM (AGT optional) | R2 |
| P09 | Held Queue | `/workbench/held` | ADM, LEAD (view) | MVP |
| P10 | Drafts and Approvals | `/workbench/drafts` | AGT, LEAD, ADM | MVP |
| P11 | Duplicate Groups | `/workbench/groups` | AGT, LEAD, ADM | MVP |
| P12 | Spam Campaign Radar | `/admin/campaigns` | ADM, LEAD (view) | R3 |
| P13 | Auto-Reply Control Centre | `/admin/auto-reply` | ADM | MVP |
| P14 | Templates and Knowledge | `/admin/templates`, `/admin/templates/:id` | ADM, LEAD (edit drafts) | MVP |
| P15 | Rules and Scoring Configuration | `/admin/config` | ADM | MVP |
| P16 | Calibration Lab | `/admin/calibration` | ADM, LEAD | R3 |
| P17 | Blocklist and Allowlist | `/admin/lists` | ADM | MVP |
| P18 | Analytics | `/workbench/analytics` | LEAD, ADM | R2 |
| P19 | Audit Log | `/admin/audit` | ADM, LEAD (limited) | MVP |
| P20 | Settings | `/admin/settings` | ADM | MVP |
| P21 | System pages (403, 404, 500, maintenance) | `/403`, `/404`, `/500` | All | MVP |

### 2.2 Navigation structure

**Customer (public and signed-in):** Submit Request, My Requests.

**Staff sidebar:**
- **Work:** Overview, Requests, Triage Mode, Held, Drafts, Duplicate Groups
- **Insights:** Analytics, Campaign Radar, Calibration Lab
- **Admin:** Auto-Reply, Templates, Rules and Scoring, Block and Allow Lists, Audit Log, Settings

Sidebar items hidden when the role has no access (the route guard still blocks direct URLs).

### 2.3 Access matrix

| Page | CUS | AGT | LEAD | ADM |
|---|---|---|---|---|
| P02 Submit | Yes | Yes (test) | Yes | Yes |
| P03, P04 My requests | Own only | No | No | No |
| P05, P06, P07 | No | Yes | Yes | Yes |
| P08 Triage | No | Optional | Yes | Yes |
| P09 Held | No | No | View | Full |
| P10 Drafts | No | Yes | Yes | Yes |
| P11 Groups | No | Yes | Yes | Yes |
| P12 Campaigns | No | No | View | Full |
| P13 Auto-Reply | No | No | View | Full |
| P14 Templates | No | No | Draft edit | Approve and publish |
| P15 Config | No | No | View | Edit and approve |
| P16 Calibration | No | No | Yes | Yes |
| P17 Lists | No | No | No | Yes |
| P18 Analytics | No | No | Yes | Yes |
| P19 Audit | No | No | Limited | Full |
| P20 Settings | No | No | No | Yes |

---

## 3. Global design system

### 3.1 Layout shell
- **Top bar** (56 px): logo, global search, notifications (`bell`), help (`help-circle`), user menu (avatar).
- **Sidebar** (240 px, collapsible to 64 px): grouped navigation with icons and labels.
- **System banner** under the top bar: shows kill-switch on, shadow mode, degraded service, or maintenance.
- **Content area:** max width 1440 px; page header with title, breadcrumb, and primary actions on the right.
- **Right drawer** (480 px) for quick views and side panels; **modals** for confirmations and reasons.
- **Breakpoints:** desktop 1280 px and above (primary for staff); tablet 768 to 1279 px; mobile below 768 px (customer pages fully responsive; staff pages usable for viewing and simple actions).

### 3.2 Status colours, labels and icons (never colour alone)

| Status | Label | Icon | Background | Text | Border |
|---|---|---|---|---|---|
| Green | Normal | `check-circle-2` | `#E6F4EA` | `#1B5E20` | `#81C784` |
| Yellow | Needs review | `alert-triangle` | `#FFF4D6` | `#8A5A00` | `#FFD54F` |
| Red | High risk | `shield-alert` | `#FDECEA` | `#B71C1C` | `#E57373` |
| Overridden | Override applied | `user-check` | neutral | neutral | dashed border |

Verify contrast of at least 4.5:1 for text on every background. Show an "Overridden" marker whenever the effective colour differs from the original assessment.

**Priority badges:** P1 `chevrons-up` "Critical", P2 `chevron-up` "High", P3 `minus` "Normal", P4 `chevron-down` "Low".

### 3.3 Typography and spacing
System font stack; base 14 px for tables, 16 px for forms; headings 20, 24 and 32 px; spacing scale 4, 8, 12, 16, 24, 32 px; table row height 48 px (compact 40 px option).

### 3.4 Button system

| Variant | Use | Style |
|---|---|---|
| Primary | Main action on a page or dialog | Solid brand colour |
| Secondary | Supporting action | Outlined |
| Danger | Mark spam, disable, delete a template draft | Solid red, **always confirmed** |
| Ghost | Low-emphasis, toolbar | Text only |
| Icon-only | Dense rows | Must have `aria-label` and a tooltip |

Every button has: default, hover, focus (visible ring), active, disabled (with a tooltip explaining why) and loading (spinner, disabled to prevent double submit).

### 3.5 Standard states for every page
- **Loading:** skeleton rows or cards, never a blank screen.
- **Empty:** icon, one-line explanation and a next action (for example "No held requests. Nice and clear.").
- **Error:** message, correlation ID, a **Retry** button (`refresh-cw`).
- **No permission:** redirect to P21 (403) with a short explanation.
- **Offline or degraded:** system banner and read-only mode where needed.

### 3.6 Feedback patterns
- **Toast** (bottom right, 5 seconds) for success and non-blocking errors.
- **Undo snackbar** (10 seconds) for reversible actions such as assign, link and hold.
- **Confirm dialog** for destructive or consequential actions; shows what will happen and the effect on the customer.
- **Reason dialog** where a reason is mandatory (override, mark spam, release, restore).

### 3.7 Global keyboard shortcuts

| Key | Action |
|---|---|
| `/` | Focus global search |
| `?` | Open shortcut help |
| `g` then `r` | Go to Requests |
| `g` then `h` | Go to Held |
| `j` / `k` | Next or previous row |
| `Enter` | Open the focused request |
| `a` | Assign |
| `r` | Reply |
| `h` | Hold |
| `o` | Override |
| `Esc` | Close dialog or drawer |

### 3.8 Accessibility, internationalisation and security
- Target WCAG 2.1 AA: keyboard reachable, visible focus, labelled controls, live regions for toasts and status changes, table headers with scope.
- Dates shown in the user's time zone with an exact timestamp on hover; relative time ("3 min ago") alongside.
- All text externalised for translation; layouts tolerate longer strings.
- All customer content is escaped on display; links open with `rel="noopener noreferrer"`; a content-security policy is set; secrets never stored in the browser; CSRF protection for cookie sessions.

---

## 4. Component catalogue

### 4.1 Layout and navigation

| ID | Component | Purpose | Inputs | States | Process and events |
|---|---|---|---|---|---|
| C01 | AppShell | Frame with sidebar, top bar, banner, content | user, role, children | Collapsed or expanded sidebar | Reads role to build navigation; stores sidebar state locally |
| C02 | SidebarNav | Grouped navigation | role, active route | Active, hover, collapsed (icons with tooltips) | Hides unauthorised items; shows held-count badge on Held |
| C03 | TopBar | Search, notifications, help, user menu | user | Notifications unread | Search opens results grouped by request ID, customer, reference; user menu: Profile (`user`), Preferences (`settings`), Sign out (`log-out`) |
| C04 | SystemBanner | Shows system-level conditions | flags | Hidden, info, warning | Shows "Auto-reply is OFF" (`power`), "Shadow mode" (`eye`), "Degraded: AI drafting unavailable" (`alert-triangle`) |
| C05 | Breadcrumbs | Location and back navigation | route trail | none | Each crumb is a link |
| C06 | RouteGuard | Blocks pages by role | roles allowed | Allowed, denied | Redirects to login or P21 (403) |

### 4.2 Status and data display

| ID | Component | Purpose | Inputs | States | Process |
|---|---|---|---|---|---|
| C07 | RiskBadge | Colour, label, icon and score together | score, colour, effective colour, overridden | Normal, overridden, loading | Shows text label and icon; tooltip lists top 2 reason codes; click opens the Score Waterfall |
| C08 | PriorityBadge | Priority level with icon | level, score | P1 to P4 | Tooltip shows factor breakdown |
| C09 | SlaTimer | Time to SLA due or breach | due time, state | On track, at risk (75%), breached | Updates each minute; text such as "Due in 2h 10m" or "Overdue 35m" with icon `clock` or `alarm-clock` |
| C10 | ReasonChip | One reason code | code, points | none | Shows friendly text and points; tooltip gives the definition; chip never conveys meaning by colour only |
| C11 | ScoreWaterfall | "Why this colour?" breakdown (I1) | assessment | Collapsed, expanded | Lists the five groups with points, cap and the signals inside; marks hard rules, the trusted cap and Red Guard notes |
| C12 | PriorityBreakdown | Priority factors | breakdown | none | Four bars: severity, time sensitivity, SLA pressure, impact |
| C13 | StatCard | One headline metric | label, value, trend, link | Loading, error | Click opens the matching filtered list |
| C14 | TrendChart | Time series | series, range | Loading, no data | Has data table alternative and text summary for screen readers |
| C15 | QueueHealthBar | Normal, Review, Held counts with oldest age | counts, ages | Warning when age exceeds target | Click opens that queue |

### 4.3 Lists and filtering

| ID | Component | Purpose | Inputs | States | Process |
|---|---|---|---|---|---|
| C16 | DataTable | Sortable, paginated table | columns, rows, sort | Loading, empty, error, selection | Column sort cycles asc, desc, none; sticky header; row focus; keyboard navigation; selection checkboxes |
| C17 | FilterBar | Filters and saved views | filter schema | Active filters as chips | Applies filters to the query string so views are linkable; "Clear all" (`x`); "Save view" (`bookmark`) |
| C18 | CursorPagination | Next and previous pages | cursor, limit | Disabled at ends | Uses `next_cursor`; page size 25, 50 or 100 |
| C19 | BulkActionBar | Actions on selected rows | selected ids, allowed actions | Hidden when none selected | Shows count; actions: Assign, Link, Hold, Release (role-based); confirms with the number affected |
| C20 | SearchBox | Search by ID, customer, text | query | Idle, searching, no results | Debounce 300 ms; minimum 2 characters |

### 4.4 Request-specific components

| ID | Component | Purpose | Inputs | States | Process |
|---|---|---|---|---|---|
| C21 | RequestRow | One row in the list | request | Normal, held, flood surplus, urgent | Shows required columns; row actions menu (`more-horizontal`) |
| C22 | SubmissionTimeline | Timestamped history of submissions and events | events | Loading, empty | Each entry has an icon, time, actor and note; filter by type |
| C23 | DuplicateGroupPanel | Shows canonical request and related copies | group | Collapsed, expanded | Similarity score per item; Unlink (`unlink`) and Merge (`merge`) actions with confirmation |
| C24 | ConversationThread | Customer and staff messages | messages | Loading, empty | Distinguishes customer, agent, automatic and internal note messages with labels and icons |
| C25 | AttachmentList | Safe attachment display | files | Scanning, clean, blocked | Shows scan status; downloads only when clean; never renders unsafe content inline |
| C26 | CustomerCard | Customer summary | customer | none | Name, ID, verification (`badge-check`), trust level, past confirmed-spam count |

### 4.5 Dialogs and feedback

| ID | Component | Purpose | Inputs | States | Process |
|---|---|---|---|---|---|
| C27 | ConfirmDialog | Confirm a consequential action | title, effect text, confirm label | Open, submitting | Focus trapped; Esc cancels; confirm button shows loading |
| C28 | ReasonDialog | Collect a mandatory reason | action, reason codes | Open, invalid, submitting | Reason code dropdown (required) and note (optional, up to 500 characters); Submit disabled until valid |
| C29 | AssignMenu | Choose team or agent | users, teams | Open | Search by name; shows current load |
| C30 | Toast | Non-blocking message | type, text | Visible 5 s | `aria-live` polite |
| C31 | UndoSnackbar | Undo a reversible action | action id | Visible 10 s | Calls the reverse endpoint if pressed |

### 4.6 Auto-reply components

| ID | Component | Purpose | Inputs | States | Process |
|---|---|---|---|---|---|
| C32 | ReplyComposer | Write, edit and send a reply or draft | request, draft, templates | Editing, saving, sending, sent, failed | Merge fields shown as tokens; character count; Save draft, Request approval, Send; Send disabled until the safety gate passes |
| C33 | SafetyGateChecklist | Shows each check pass or fail (I7) | check results | Running, all passed, failed | Seven checks (eligible, grounded, no extra personal data, no unsupported action claim, approved links, verified recipient, not duplicate or loop); a failed check lists the fix |
| C34 | TemplatePicker | Choose an approved template | intent, language | Open | Filters by intent; preview pane; only approved versions listed |
| C35 | ReplySourceCard | "Why this reply?" (I8) | template or article, version | none | Shows source, version, approver and the fields filled |

### 4.7 Admin and configuration components

| ID | Component | Purpose | Inputs | States | Process |
|---|---|---|---|---|---|
| C36 | ConfigEditor | Edit scoring and limits | config | Pristine, dirty, invalid, saving | Form sections plus a read-only JSON view; live validation (caps sum to 100, thresholds do not overlap, points within caps) |
| C37 | DiffViewer | Compare two versions | old, new | none | Highlights changed values with old and new side by side |
| C38 | SimulatorPanel | Replay recent requests under a draft (I11) | draft config, sample size | Idle, running, done | Shows counts moving between colours, new Red items, new Green items and sample rows |
| C39 | KillSwitch | Instant disable of auto-reply | state | On, off, changing | Needs confirmation; shows who changed it and when; effect within seconds |
| C40 | StageSelector | Select auto-reply stage 0 to 5 | stage, allowed | none | Locks stages above the approved one |

### 4.8 Utility components

| ID | Component | Purpose | Process |
|---|---|---|---|
| C41 | EmptyState | Friendly empty message | Icon, text, optional action |
| C42 | ErrorState | Error with retry | Shows correlation ID and a Retry button |
| C43 | Skeleton | Loading placeholder | Matches the layout it replaces |
| C44 | AuditList | Compact audit entries | Actor, action, reason and time; link to the full audit page |
| C45 | FormField | Labelled input with validation | Label, hint, error text linked by `aria-describedby`; validates on blur and on submit |
| C46 | ChallengeWidget | CAPTCHA or other challenge shown only when needed | Appears only when a risk or limit rule asks for it; accessible alternative provided |
| C47 | FileUploader | Attachment upload | Allowed types and size shown; progress bar; type and size validated before upload; virus scan status afterwards |

### 4.9 Deep-dive: how key components work

**C16 DataTable**
1. Receives `columns`, `rows`, `sort`, `loading`, `error`.
2. On sort click, updates the query string and refetches from the server (sorting happens on the server so priority sorting is consistent).
3. Keyboard: arrow keys move focus; `Space` selects; `Enter` opens.
4. Virtualises rows above 200 items.

**C17 FilterBar**
1. Each filter writes to the URL (for example `?colour=YELLOW&priority=P1,P2`).
2. Changing a filter resets pagination to the first page.
3. Saved views store the query string with a name per user.

**C11 ScoreWaterfall**
1. Loads the assessment (`GET /requests/{id}/assessment`).
2. Draws one row per group: name, points, cap, a bar and an expand control.
3. Expanding shows each signal with its points, reason code and evidence text.
4. Below the groups: hard rule (if any), trusted-customer cap (if applied), final score and colour with the scoring version.
5. Shows an "Original assessment" and an "Effective status" line when an override exists.

**C28 ReasonDialog**
1. Opens from Override, Mark spam, Release or Restore.
2. Shows what changes (for example "Red to Green").
3. Submit is enabled only when a reason code is chosen.
4. On success, writes the action, shows a toast and refreshes the row.

**C32 ReplyComposer with C33**
1. Opens with a suggested draft from the policy engine, or a template chosen in C34.
2. Any edit re-runs the safety checks (debounced 500 ms).
3. If all checks pass, **Send** is enabled; if one fails, it shows the failing check and the fix.
4. Send uses an idempotency key; double-clicking cannot send twice.
5. After sending, the message appears in the thread with the delivery state.

**C36 ConfigEditor with C38 and C37**
1. Staff edits values; validation runs live.
2. **Simulate** runs the draft on the last N requests and shows differences.
3. **Submit for approval** creates a pending version.
4. A second admin reviews the diff and approves or rejects.
5. Approved versions can be activated; **Rollback** reactivates a previous version.

---

## 5. Page specifications

Every page below follows the same structure: purpose and access, layout, data and fields, buttons, step-by-step flow, states and rules, acceptance criteria. Buttons list the icon (Lucide name), the action, who may use it and what happens.

### P01 Login

**Route** `/login` · **Roles** all · **Release** MVP · **Purpose:** sign in and send each person to the right home page.

**Layout**
```
+--------------------------------------+
|           [logo]  Smart Requests     |
|   Email    [______________________]  |
|   Password [______________] (eye)    |
|   [ Sign in ]   [ Continue with SSO ]|
|   Forgot password?                   |
+--------------------------------------+
```

| Control | Icon | Action | Result |
|---|---|---|---|
| Sign in | `log-in` | Submit credentials | Success: redirect by role (customer to `/my/requests`, staff to `/workbench`) |
| Continue with SSO | `key-round` | Start single sign-on | Redirect to the identity provider |
| Show or hide password | `eye` / `eye-off` | Toggle visibility | Text of the field changes; `aria-pressed` set |
| Forgot password | none (link) | Open reset flow | Sends a reset link; response is always the same message |

**Flow:** enter email and password, validate format, call the sign-in API, create the session, redirect. Staff accounts require a second factor (SHOULD).

**Rules:** generic error "Email or password is incorrect" (do not reveal which); lock after 5 failed attempts in 15 minutes with a friendly wait message; never autofill secrets into logs.

**Acceptance:** [ ] keyboard-only sign in works [ ] wrong password shows the generic error [ ] each role lands on the right page [ ] session expiry returns to login and keeps the intended URL.

---

### P02 Submit Request (customer)

**Route** `/submit` and `/submit/received/:ref` · **Roles** customer or public · **Release** MVP · **Purpose:** let a customer send a clear request and get a reference number.

**Fields**

| Field | Type | Rules | Error text |
|---|---|---|---|
| Full name | text | Required when not signed in; 2 to 80 characters | "Please enter your name." |
| Email | email | Required when not signed in; valid format | "Please enter a valid email." |
| Subject | text | Required; 5 to 120 characters | "Subject must be 5 to 120 characters." |
| Category | dropdown | Optional (Booking, Payment, Refund, Account, Other); detected automatically if empty | none |
| Booking or order reference | text | Optional; pattern from configuration | "That reference format isn't recognised." |
| Message | textarea | Required; 20 to 5000 characters; live counter | "Please give us a few more details (at least 20 characters)." |
| Attachments | file | Up to 5 files, 10 MB each; types from configuration | "This file type or size isn't allowed." |
| Privacy consent | checkbox | Required | "Please accept the privacy notice to continue." |
| Honeypot (hidden) | text | Invisible to people and screen readers; must stay empty | none (a filled value is a spam signal) |
| Client token | hidden | Generated by the page script; timing and token feed the behaviour signals | none |

**Layout**
```
Header: "Contact support"
[Name] [Email]
[Subject]
[Category v] [Booking reference]
[Message ........................ 0/5000]
[ Attach files ]  file chips (x)
[x] I accept the privacy notice
[ Submit request ]
```

| Control | Icon | Action | Result |
|---|---|---|---|
| Submit request | `send` | Validate and submit | Disabled with a spinner while sending; success page with the reference |
| Attach files | `paperclip` | Open file picker | Upload progress, scan status |
| Remove file | `x` | Remove an attachment | File removed from the list |
| Copy reference | `copy` | Copy to clipboard | Toast "Reference copied" |
| Track request | `eye` | Open P04 | Only shown if signed in |
| Send another | `plus` | Reset the form | Empty form |

**Flow**
1. Page load: generate an idempotency key and record the load time.
2. Customer fills the form; fields validate on blur.
3. Submit: validate all fields; if invalid, focus the first error.
4. Call `POST /requests` with the idempotency key. The server stores the request before answering.
5. Success: show the reference number, a plain statement of what happens next, and a response time only if configured.
6. If a challenge is required, show C46 and retry after it is solved.

**Rules and states**
- Rate limited (`429`): show "You've sent several requests quickly. Please try again in {n} seconds." and keep the typed text.
- Network or server error: keep the form data and show **Retry**.
- Pressing Submit twice sends one request (button disabled and idempotency key).
- The page never reveals spam rules or the risk colour.

**Acceptance:** [ ] required fields validated [ ] double submit creates one request [ ] honeypot is hidden from assistive technology [ ] 429 shows a friendly message and preserves text [ ] reference number is shown and copyable.

---

### P03 My Requests (customer)

**Route** `/my/requests` · **Roles** customer · **Release** R2 · **Purpose:** show a customer's own requests and their status.

**Columns:** reference, subject, customer-facing status (Received, In progress, Waiting for you, Resolved), submitted date, last update. **Never** show risk score, colour or reason codes.

| Control | Icon | Action | Result |
|---|---|---|---|
| New request | `plus` | Go to P02 | Opens the form |
| View | `eye` | Open P04 | Opens the thread |
| Status filter | `filter` | Filter list | Updates the list |

**States:** empty ("You haven't sent any requests yet" with a **New request** button); loading skeleton; error with Retry.

**Acceptance:** [ ] only the customer's own requests are returned [ ] other customers' references return 404 (T25).

---

### P04 My Request Thread (customer)

**Route** `/my/requests/:ref` · **Roles** customer · **Release** R2 · **Purpose:** show the conversation and let the customer reply or ask for a person. (Innovation I14.)

**Layout:** header with reference and status; conversation (customer, staff and "Automatic reply" labelled messages); reply box; side note about what to expect.

| Control | Icon | Action | Result |
|---|---|---|---|
| Send message | `send` | Add a follow-up | Appended to the thread; a new assessment may run |
| Attach file | `paperclip` | Add attachment | Same rules as P02 |
| Ask for a person | `user-round` | Set the human-requested flag | Request routed to an agent; confirmation message |
| Mark as resolved | `check` | Close from the customer side | Status Resolved; can be reopened by replying |
| Contact support | `life-buoy` | Alternate route when a request is held or unanswered | Opens a contact route that reaches staff |

**Held requests:** show a neutral message ("We're reviewing your request") with the **Contact support** route; never say "spam".

**Acceptance:** [ ] automatic replies are labelled [ ] held requests show neutral wording [ ] follow-up messages are linked to the same thread.

---

### P05 Overview Dashboard

**Route** `/workbench` · **Roles** AGT, LEAD, ADM · **Release** MVP · **Purpose:** one-glance health of the queues and what needs attention now.

**Layout**
```
[Open] [Normal] [Needs review] [High risk held] [Urgent review] [SLA at risk] [Auto-replies today]
[ QueueHealthBar: Normal 120 | Review 34 | Held 12 (oldest 3h 10m) ]
[ Urgent-review lane (top 5) ]      [ Held ageing alerts ]
[ Volume by colour: trend chart ]   [ My assignments ]
[ Recent admin actions (audit) ]
```

**Widgets:** StatCards (C13), QueueHealthBar (C15), urgent-review lane (Yellow items at P1; innovation I4), held-age alerts (items near or past the review SLA; innovation I5), TrendChart (C14), my assignments, recent actions (C44).

| Control | Icon | Action | Result |
|---|---|---|---|
| Date range | `calendar` | Choose Today, 7 days, 30 days | Reloads widgets |
| Refresh | `refresh-cw` | Reload now | Shows "Updated just now" |
| Card click | `arrow-right` | Open the matching filtered list | P06 with filters set |
| Open request | `external-link` | Open P07 | Detail page |

**Flow:** load `GET /analytics/overview` plus lists; refresh every 30 seconds; show "Updated {time}" and stop polling when the tab is hidden.

**Acceptance:** [ ] each card opens the right filtered list [ ] Yellow P1 items appear in the urgent lane [ ] held items past the SLA show an alert.

---

### P06 Request List

**Route** `/workbench/requests` · **Roles** AGT, LEAD, ADM · **Release** MVP · **Purpose:** the main working list (essential feature E10).

**Layout**
```
Title: Requests (214)         [Export] [Triage Mode] [Refresh]
Tabs: Normal 120 | Review 34 | Held 12 | All 214
[Search] [Colour v] [Priority v] [Status v] [Intent v] [Assignee v] [Date v] [Clear]
Pinned: Held for review (12) - oldest 3h 10m  [Open Held Queue]   (LEAD, ADM)
Table: [ ] Customer | Request | Submitted | Subs | Risk | Priority/SLA | Assigned | Auto-reply | Actions
Bulk bar (when rows selected): 3 selected  [Assign] [Link] [Hold]
Pagination: < 1 2 3 >   Rows: 50 v
```

**Columns**

| Column | Content | Notes |
|---|---|---|
| Select | Checkbox | For bulk actions |
| Customer | Name, ID, `badge-check` if verified | Click opens a customer drawer |
| Request | Title, preview (about 100 characters), intent chip | Held rows show a lock icon |
| Submitted | Relative time, exact on hover, age | Sort option |
| Submissions | Number with `layers` icon | Tooltip: counts in 10 minutes, 60 minutes and 24 hours |
| Risk | RiskBadge: icon, label and score | Overridden marker when applicable |
| Priority and SLA | PriorityBadge and SlaTimer | Default sort key |
| Assigned | Avatar and name | Empty shows "Unassigned" |
| Auto-reply | Chip: Not eligible, Drafted, Sent, Failed, Held | Click opens the reply panel in P07 |
| Actions | Row menu | See below |

**Row actions**

| Action | Icon | Who | Available when | Result |
|---|---|---|---|---|
| Open | `external-link` | AGT, LEAD, ADM | Always | P07 |
| Assign | `user-plus` | AGT, LEAD, ADM | Not held | Assign menu, then toast and undo |
| Reply | `message-square-reply` | AGT, LEAD, ADM | Not held, not sensitive-only | Opens P07 with the composer |
| Link as duplicate | `link` | AGT, LEAD, ADM | Group candidate exists | Link dialog |
| Hold | `pause-circle` | LEAD, ADM | Not held | Moves to Held with a reason |
| Release | `unlock` | ADM | Held | Reason dialog, then moves to Review |
| Mark spam | `ban` | ADM | Any | Confirm and reason; request stays recoverable |
| Override colour | `sliders-horizontal` | ADM | Any | Reason dialog |
| Reassess | `rotate-cw` | AGT, LEAD, ADM | Any | Appends a new assessment |

**Controls:** tabs (`inbox`, `eye`, `lock`, `list`), filter chips, **Export** (`download`) for LEAD and ADM (streams the current filtered view; not capped at a small row limit), **Triage Mode** (`zap`) opens P08.

**Flow**
1. Load `GET /requests` with the filters from the URL and the default sort `priority_desc`.
2. Each filter or sort change updates the URL and refetches from the first page.
3. Poll every 5 seconds for new items; show "N new requests" instead of reordering rows under the user's cursor.
4. Selecting rows reveals the bulk bar; bulk actions ask for confirmation with the count.
5. Row actions call the matching endpoint; show a toast, update the row and offer undo where reversible.

**Rules and states:** Red items are shown only in Held and All tabs and never in the Normal tab; priority sort never uses the risk score; empty states differ per tab ("No held requests"); error state offers Retry.

**Acceptance:** [ ] all required columns present [ ] sorting by priority is default [ ] Red rows are held and recoverable [ ] filter state survives refresh [ ] keyboard navigation works.

---

### P07 Request Detail

**Route** `/workbench/requests/:id` · **Roles** AGT, LEAD, ADM · **Release** MVP · **Purpose:** everything needed to understand, decide and respond to one request.

**Layout**
```
< Prev   REQ-12345   [RiskBadge] [PriorityBadge] [SlaTimer]   Next >
[Assign] [Reply] [Link] [Hold] [Release] [Mark spam] [Override] [Reassess] [..]
Banners: Held | Flood surplus | Sensitive | Human requested
+-----------------------------+  +---------------------------------+
| Conversation thread         |  | Tabs: Risk | Priority | Customer|
| (customer, agent, auto,     |  |       Duplicates | History      |
|  internal notes)            |  |       Auto-reply | Files | Audit|
| Reply composer (C32)        |  |                                 |
+-----------------------------+  +---------------------------------+
```

**Panels**

| Panel | Content | Components |
|---|---|---|
| Risk | Score, colour, effective colour, reason chips, **Score Waterfall** (I1), **Red Guard badges** (I2: "Repetition alone cannot reach Red", hard rule fired, trusted cap applied), original versus override | C07, C10, C11 |
| Priority | Level, SLA due, factor breakdown | C08, C09, C12 |
| Customer | Name, ID, verification, trust level, past confirmed spam, other requests | C26 |
| Duplicates | Canonical request, related copies with similarity, link and unlink | C23 |
| History | Timestamped submissions and events | C22 |
| Auto-reply | Decision and reason, template or article source (I8), Safety Gate checklist (I7), drafted or sent message | C32, C33, C35 |
| Files | Attachments with scan status | C25 |
| Audit | Every action with actor, reason and time | C44 |

**Buttons**

| Button | Icon | Who | Flow |
|---|---|---|---|
| Assign | `user-plus` | AGT, LEAD, ADM | Choose team or agent; assignment saved; timeline entry |
| Reply | `message-square-reply` | AGT, LEAD, ADM | Focus the composer; safety gate runs before Send |
| Link or merge | `link` | AGT, LEAD, ADM | Search the related request; confirm; group updates; Unlink (`unlink`) reverses |
| Hold | `pause-circle` | LEAD, ADM | Reason; status Held |
| Release | `unlock` | ADM | Reason; status In review; auto-reply re-evaluated |
| Mark spam | `ban` | ADM | Confirm, reason; status Confirmed spam; **Restore** (`undo-2`) appears; nothing deleted |
| Override colour | `sliders-horizontal` | ADM | Choose new colour and reason; effective colour changes; original kept; audit entry |
| Reassess | `rotate-cw` | AGT, LEAD, ADM | New assessment appended with a new timestamp |
| Previous or next | `chevron-left` / `chevron-right` | All staff | Move within the list the user came from |
| Copy reference | `copy` | All staff | Toast "Copied" |
| More | `more-horizontal` | All staff | Add internal note (`sticky-note`), blocklist sender (`shield-ban`, ADM) |

**End-to-end flow (override example)**
1. Admin opens P07 for a Red request and reads the Score Waterfall.
2. Clicks **Override colour**; the Reason dialog opens (C28).
3. Chooses "Green" and the reason "Verified genuine"; adds a note.
4. The app calls `POST /requests/{id}/override`; the server checks the role and requires the reason.
5. The header shows Green with an "Overridden" marker; the Risk panel shows "Original: Red 85, Effective: Green".
6. The request moves to the normal queue; the auto-reply policy is re-evaluated; the audit panel gains an entry.
7. A toast confirms; Undo is available for 10 seconds.

**Banners**
- Held: "This request is held for review. The customer has not been told details."
- Flood surplus: "Held as surplus copy. Canonical request: REQ-12301 (link)."
- Sensitive: "Sensitive topic. Only a person can reply."
- Human requested: "Customer asked for a person."

**States:** loading skeleton per panel; a failed panel shows its own Retry so the rest remains usable; 404 and 403 go to P21.

**Acceptance:** [ ] Score Waterfall matches the stored breakdown [ ] override requires a reason and preserves the original [ ] Send is disabled until the safety gate passes [ ] unlink and restore work [ ] every action appears in the audit panel [ ] other customers' data is never reachable.

---

### P08 Triage Mode (innovation I6)

**Route** `/workbench/triage` · **Roles** LEAD, ADM (agents optional) · **Release** R2 · **Purpose:** review many Yellow or Held requests quickly, one at a time, with the keyboard.

**Layout**
```
Source: [Review v]  Progress: 7 of 34 [=====>      ]        [Exit]
+--------------------------------------+  +----------------------------+
| REQ-12345  Customer A. Rahman        |  | Decision                   |
| "I paid but have no confirmation..." |  | [1] Confirm and route      |
| Submissions: 3 in 10 min             |  | [2] Override to Green      |
| Mini Score Waterfall (top signals)   |  | [3] Keep held              |
| Duplicate group (canonical shown)    |  | [4] Mark spam              |
+--------------------------------------+  | [L] Link duplicate [S] Skip|
                                          +----------------------------+
```

| Key | Button | Icon | Role | Result |
|---|---|---|---|---|
| `1` | Confirm and route | `check` | LEAD, ADM | Accepts the classification, sends to the right queue |
| `2` | Override to Green | `check-circle-2` | ADM | Inline reason chips appear; needs one reason |
| `3` | Keep held | `pause-circle` | LEAD, ADM | Leaves it held; moves on |
| `4` | Mark spam | `ban` | ADM | Inline reason chips; request stays recoverable |
| `L` | Link duplicate | `link` | LEAD, ADM | Opens a quick search |
| `S` | Skip | `skip-forward` | All | Moves to the next item |
| `Z` | Undo | `undo-2` | All | Reverses the last action within 10 seconds |
| `?` | Help | `keyboard` | All | Shows the key map |

**Flow:** choose the source queue; the app loads items in review order; each decision calls the matching API; the next item loads automatically; a reason is still **required** for override and spam (chosen by pressing a number on the reason chips).

**Rules:** actions are audited exactly like in P07; the session shows a summary at the end (counts per decision); permissions are checked server-side for every key.

**Acceptance:** [ ] full review possible without a mouse [ ] undo works [ ] no action without a reason where required [ ] audit entries created.

---

### P09 Held Queue

**Route** `/workbench/held` · **Roles** ADM (full), LEAD (view) · **Release** MVP · **Purpose:** review Red and flood-surplus items; make sure nothing waits too long (essential E11, innovation I5).

**Layout**
```
Held for review: 12   Oldest: 3h 10m   Review SLA: 4h   Overdue: 1
[Reason v] [Age v] [Hard rule v] [Search]                 [Sample for QA]
Table (grouped): [ ] Customer | Preview | Reasons | Score | Held because | Held for | Group | Actions
  v REQ-12301 (canonical, Yellow)  +24 surplus copies
      REQ-12302 flood surplus ...   [Release]
```

| Control | Icon | Who | Action | Result |
|---|---|---|---|---|
| Release | `unlock` | ADM | Reason dialog | Status In review; auto-reply re-evaluated |
| Mark spam | `ban` | ADM | Confirm and reason | Confirmed spam; recoverable |
| Override | `sliders-horizontal` | ADM | Reason dialog | Effective colour changes |
| Open | `external-link` | ADM, LEAD | Open P07 | Detail |
| Expand group | `chevron-down` | ADM, LEAD | Show surplus copies | Lists copies with similarity |
| Bulk release or spam | `unlock` / `ban` | ADM | Confirm with count and reason | Applies to selected only |
| Sample for QA | `shuffle` | ADM, LEAD | Open a random held sample | Used for false-positive checks |
| Block sender | `shield-ban` | ADM | Add to blocklist with reason | Appears in P17 |

**Columns:** "Held because" shows the cause in words: hard rule name, flood rule, or "score 78".

**Timers (I5):** each row shows time held; items near the SLA are amber with the `clock` icon and text "Due in 40m", overdue items show `alarm-clock` and "Overdue 35m". The top summary alerts the lead.

**Rules:** nothing is released automatically; bulk actions list how many items will change; no delete control exists on this page.

**Acceptance:** [ ] canonical request stays visible while surplus copies are grouped [ ] overdue items highlighted with text [ ] bulk actions require confirmation and reason [ ] every action audited.

---

### P10 Drafts and Approvals

**Route** `/workbench/drafts` · **Roles** AGT, LEAD, ADM · **Release** MVP · **Purpose:** review replies the system drafted or could not send automatically.

**Columns:** request, intent, draft preview, source (template or **AI-assisted** with `sparkles`), Safety Gate status (`shield-check` pass, `shield-x` fail), created, assignee.

| Control | Icon | Action | Result |
|---|---|---|---|
| Open | `panel-right-open` | Open the draft in a side drawer with the composer | Shows full draft, source card and safety checklist |
| Edit | `edit-3` | Change the text | Safety checks re-run |
| Approve and send | `send` | Send the reply | Disabled unless all checks pass; sent once (idempotency) |
| Reject | `x-circle` | Discard the draft with a reason | Draft closed; the request returns to the queue |
| Reassign | `user-plus` | Pass to another person | Assignment saved |

**Flow:** open a draft, read the request context, check the source card and checklist, edit if needed, approve. The send result (queued, sent, failed) appears in the drawer and the thread.

**Rules:** AI-assisted drafts are always labelled; a failed check blocks sending and shows the fix; the approver is recorded.

**Acceptance:** [ ] cannot send with a failed check [ ] label for AI drafts [ ] approver and final text stored.

---

### P11 Duplicate Groups (innovation I3)

**Route** `/workbench/groups` · **Roles** AGT, LEAD, ADM · **Release** MVP · **Purpose:** manage related submissions so each genuine issue is handled once.

**Columns:** canonical request, group size, similarity range, time span, customers (one or several), status, auto-reply sent (yes or no).

| Control | Icon | Action | Result |
|---|---|---|---|
| Open group | `panel-right-open` | Drawer with all members | Similarity bars; new-content highlights |
| Merge all | `merge` | Merge members under the canonical request | Confirmation first; threads combined |
| Unlink item | `unlink` | Remove one member | Becomes its own request and is re-scored |
| Mark as separate issues | `split` | Split the group | Each request handled separately |
| Choose canonical | `star` | Change the canonical request | Group re-labelled |

**Rules:** follow-ups that add new information are shown as "Follow-up" not "Duplicate"; one acknowledgement per group (I9); nothing is deleted.

**Acceptance:** [ ] members show similarity and what is new [ ] merge and unlink reversible within the session [ ] a group of 4 receives one acknowledgement.

---

### P12 Spam Campaign Radar (innovation I13)

**Route** `/admin/campaigns` · **Roles** ADM (full), LEAD (view) · **Release** R3 · **Purpose:** spot and handle coordinated spam in one place.

**Cards:** each cluster shows sample text, number of customers and requests, time window, first seen, common links or domains, average risk.

| Control | Icon | Who | Result |
|---|---|---|---|
| Open examples | `eye` | ADM, LEAD | Opens a list of cluster members |
| Exclude item | `minus-circle` | ADM | Removes an item from the bulk action |
| Hold all | `pause-circle` | ADM | Holds the selected items with a reason |
| Mark spam | `ban` | ADM | Confirm with count and reason |
| Block domain | `shield-ban` | ADM | Adds domain to the blocklist |
| Release all | `unlock` | ADM | Reason dialog, selected only |

**Rules:** bulk actions always show how many requests change and list any verified customers inside the cluster for exclusion; allowlisted customers are never selected automatically.

**Acceptance:** [ ] cluster members visible before any bulk action [ ] verified customers flagged [ ] audit entry per request.

---

### P13 Auto-Reply Control Centre (essential E12; innovations I9, I10)

**Route** `/admin/auto-reply` · **Roles** ADM (full), LEAD (view) · **Release** MVP (shadow comparison R2) · **Purpose:** control and monitor automatic replies safely.

**Sections**

| Section | Content |
|---|---|
| Master controls | Kill switch (C39), current stage (C40), shadow mode switch |
| Channels | On or off per channel |
| Intents | Table: intent, mode (auto-answer, acknowledge, handoff, off), minimum confidence, template, enabled |
| Limits | Replies per conversation per 24 hours (default 2), cooldown minutes (default 10) |
| Test mode | Paste a sample message; see colour, intent, decision, draft and safety checks without sending |
| Shadow comparison | What the system would have sent versus what staff did; agreement rate; list of disagreements |
| Delivery health | Sent, failed, bounced, loop-protection hits |

| Control | Icon | Action | Result |
|---|---|---|---|
| Kill switch | `power` | Toggle with confirmation | Auto-reply stops within seconds; banner appears everywhere; intake continues |
| Change stage | `layers-3` | Select stage 0 to 5 with confirmation | Takes effect for new requests |
| Shadow mode | `eye` | Toggle | No customer-facing sends; decisions recorded |
| Save settings | `save` | `PUT /admin/automation-settings` | Toast; audit entry |
| Run test | `play` | Dry run on sample text | Shows result panel |
| Export disagreements | `download` | CSV | File download |

**Flow (turn on Stage 1):** open page, confirm the checklist (templates approved, shadow results reviewed), choose Stage 1, confirm, save, see the banner "Auto-reply: Stage 1".

**Rules:** stages cannot jump over an unapproved stage; the kill switch is always visible and always works; changes are audited with the person and time.

**Acceptance:** [ ] kill switch stops sends within seconds [ ] test mode sends nothing [ ] stage change requires confirmation [ ] shadow results shown with agreement rate.

---

### P14 Templates and Knowledge

**Routes** `/admin/templates`, `/admin/templates/:id` · **Roles** ADM (approve and publish), LEAD (create and edit drafts) · **Release** MVP · **Purpose:** manage the approved wording used for automatic replies.

**List columns:** name, intent, language, version, status (Draft, In review, Approved, Retired), last edited, approver.

**Editor fields:** name, intent, language, subject, body, notes. **Merge-field palette:** `{{customer_name}}`, `{{request_id}}`, `{{required_information}}`, `{{sla_hours}}` (only if configured). Live preview with sample data.

**Automatic checks:** unknown placeholders, banned phrases that claim completed actions (for example "refund has been processed"), links outside the approved domains, length limits.

| Control | Icon | Who | Result |
|---|---|---|---|
| New template | `plus` | LEAD, ADM | Opens editor |
| Save draft | `save` | LEAD, ADM | Draft version saved |
| Preview | `eye` | LEAD, ADM | Shows rendered text with sample data |
| Submit for approval | `send` | LEAD, ADM | Status In review |
| Approve | `check` | ADM (not the author) | Becomes the live version |
| Reject | `x` | ADM | Back to Draft with a comment |
| Retire | `archive` | ADM | Never used again; history kept |
| Duplicate | `copy` | LEAD, ADM | New draft from an existing template |
| Version history | `history` | LEAD, ADM | List with compare |

**Rules:** only Approved versions are used for automatic sends; editing an approved template creates a new version; approved templates are retired, not deleted; the author cannot approve their own change.

**Knowledge articles:** title, body, owner, review-by date, tags; shown to the composer and used only when approved.

**Acceptance:** [ ] banned-phrase check blocks submission [ ] author cannot approve own template [ ] version history kept.

---

### P15 Rules and Scoring Configuration (essential E2; innovations I11, I15)

**Route** `/admin/config` · **Roles** ADM (edit and approve), LEAD (view) · **Release** MVP (simulator and maker-checker R2) · **Purpose:** view and safely change scoring, limits and priority rules.

**Tabs:** Scoring (group caps, signal points, thresholds) · Hard rules · Rate limits · Flood rule · Priority · Versions and approvals · Simulator.

| Control | Icon | Who | Result |
|---|---|---|---|
| Edit a draft | `edit-3` | ADM | Active version is read-only; edits happen in a draft |
| Simulate | `flask-conical` | ADM | Replays recent requests under the draft (C38) |
| Submit for approval | `send` | ADM | Creates a pending version |
| Approve or reject | `check` / `x` | A different ADM | Approve makes it eligible to activate |
| Activate | `rocket` | ADM | Becomes the active version; `ConfigPublished` event |
| Rollback | `history` | ADM | Reactivates a previous version |
| Compare versions | `git-compare` | ADM, LEAD | Opens the diff viewer (C37) |
| Export JSON | `download` | ADM, LEAD | Downloads the configuration |

**Validation (live and at publish):** group caps sum to 100; `green_max` is below `yellow_max`; each signal's points do not exceed its group cap; frequency cap plus duplicate cap does not exceed 40 (keeps repetition below Red); trusted cap is 69 or lower; rate limits are positive integers. Invalid configurations cannot be submitted (T29).

**Simulator output:** requests changing colour (Green to Yellow, Yellow to Red and so on), count of new Red items, sample rows with before and after scores, and a warning when new Red items include verified customers.

**Acceptance:** [ ] cannot activate an invalid configuration [ ] second approver required [ ] simulator shows colour changes [ ] rollback works and is audited.

---

### P16 Calibration Lab (innovation I12)

**Route** `/admin/calibration` · **Roles** ADM, LEAD · **Release** R3 · **Purpose:** measure how well the scoring matches human labels.

**Content:** dataset list (golden sets), run results (precision, recall and false-positive rate per colour), **confusion matrix**, a threshold sweep chart, side-by-side comparison of two configurations, drift panel (override rate and Red share over time).

| Control | Icon | Result |
|---|---|---|
| Upload dataset | `upload` | Adds labelled examples (validated format) |
| Run | `play` | Scores the dataset with the chosen configuration |
| Compare | `git-compare` | Two configurations side by side |
| Export report | `download` | Saves metrics and misclassified items |

**Rules:** reported metrics must come from items not used for tuning; each result stores the configuration version and dataset version.

**Acceptance:** [ ] metrics reproducible for the same dataset and version [ ] misclassified items listed.

---

### P17 Blocklist and Allowlist

**Route** `/admin/lists` · **Roles** ADM · **Release** MVP · **Purpose:** manage known bad and known good senders, domains and links.

**Tabs:** Blocklist, Allowlist. **Columns:** type (email, domain, customer, URL domain), value, reason, added by, date, expiry.

| Control | Icon | Result |
|---|---|---|
| Add entry | `plus` | Dialog with type, value, reason, optional expiry |
| Remove | `trash-2` | Confirm and reason; entry removed (history kept in audit) |
| Import | `upload` | CSV with validation preview |
| Export | `download` | CSV download |

**Rules:** an allowlist entry never bypasses hard rules H1 (malicious link) or H4 (severe abuse or threat); the page states this in a visible note.

**Acceptance:** [ ] expiry honoured [ ] removal audited [ ] allowlist note visible.

---

### P18 Analytics

**Route** `/workbench/analytics` · **Roles** LEAD, ADM · **Release** R2 · **Purpose:** show quality, workload and response performance (essential E16).

**Widgets:** volume by colour; Red share versus baseline; reviewed false-positive rate; override rate; median time to first acknowledgement; auto-reply sent, failed and edit or reject rate; SLA compliance by priority; held-age distribution; workload per agent.

| Control | Icon | Result |
|---|---|---|
| Date range | `calendar` | Reloads all widgets |
| Compare to previous | `git-compare` | Overlays the previous period |
| Export CSV | `download` | Downloads the current view |

**Rules:** every chart has a data-table alternative and a text summary; empty periods show "No data for this period".

**Acceptance:** [ ] numbers match the audit and request data [ ] accessible alternatives present.

---

### P19 Audit Log

**Route** `/admin/audit` · **Roles** ADM (full), LEAD (request-level, limited) · **Release** MVP · **Purpose:** show who did what and when (essential E13).

**Filters:** actor, action type, request ID, date range. **Columns:** time, actor type and ID, event type, request link, summary. Expanding a row shows the metadata with personal data redacted.

| Control | Icon | Result |
|---|---|---|
| Expand row | `chevron-down` | Shows details |
| Open request | `external-link` | Opens P07 |
| Export | `download` | ADM only |

**Rules:** read-only; there is **no edit or delete control**; every export is itself logged.

**Acceptance:** [ ] scores, overrides, replies and configuration changes appear [ ] no way to alter entries.

---

### P20 Settings

**Route** `/admin/settings` · **Roles** ADM · **Release** MVP · **Purpose:** manage people and operating rules.

| Tab | Content | Main controls |
|---|---|---|
| Users and roles | List, role, status | Invite (`user-plus`), change role, deactivate (`user-x`) |
| Teams | Team names and members | Create, edit |
| SLA targets | Target hours per priority level | Edit, save |
| Intents and categories | Severity per intent, sensitive flag, required fields per intent | Add, edit |
| Retention and privacy | Retention period per data type; export and deletion request handling | Edit, run report |
| Channels | Enabled channels and settings | Toggle |
| Notifications | Alerts for held age, queue depth, failures | Toggle, add recipients |

**Rules:** the last administrator cannot be deactivated; role changes are audited; sensitive-category changes need confirmation.

**Acceptance:** [ ] role change takes effect on next request [ ] SLA targets feed the priority engine.

---

### P21 System pages

| Page | Icon | Message | Buttons |
|---|---|---|---|
| 403 No permission | `lock` | "You don't have access to this page." | Go to home, Switch account |
| 404 Not found | `search-x` | "We couldn't find that page or request." | Go to home |
| 500 Error | `server-crash` | "Something went wrong." plus correlation ID | Retry (`refresh-cw`), Go to home |
| Maintenance | `wrench` | "We're updating the system. Please try again shortly." | Retry |

All system pages are accessible and do not reveal internal details.

---

## 6. End-to-end flows

Each flow lists the actor, the page or component, and what the system does at each step.

### FL1 Customer submits a normal request (Green)
1. Customer opens **P02**, fills the form, accepts the privacy notice, presses **Submit request** (C45, C47).
2. Browser sends `POST /requests` with an idempotency key; the server rate-limits, validates and **stores the request first**.
3. Customer sees the reference number on `/submit/received/:ref`.
4. A worker normalises the text, computes signals, and the scoring engine returns a score of 0 to 30 (Green).
5. Priority engine sets the level and SLA due time; the request appears in the **Normal** tab of **P06**.
6. The auto-reply policy sends one safe acknowledgement (Stage 1); the safety gate passes; the message is delivered and logged.
7. An agent later opens it from P06 (FL5).

### FL2 Customer sends repeated similar messages (Yellow, not spam)
1. A trusted customer submits three similar messages in ten minutes.
2. The duplicate analyzer links them as a **duplicate group** with the first as canonical.
3. Score is 31 (burst 15 plus near-duplicates 16): **Yellow**, reasons `BURST_SUBMISSIONS` and `NEAR_DUPLICATE`.
4. The Review tab shows the canonical request with the group badge; **P11** lists the group.
5. Only **one** acknowledgement is sent for the group, with the duplicate-group note (I9).
6. An agent opens P07, sees the Red Guard badge "Repetition alone cannot reach Red", and merges or answers once.

### FL3 Spam burst (Red, held)
1. A new unverified account sends eight identical promotional messages with links, very fast.
2. Signals add up to 85: **Red**; the requests enter the Held queue (P09) with reason codes.
3. No detailed automatic reply is sent; `HOLD_FOR_ADMIN` is recorded.
4. The admin opens P09 (or the Campaign Radar P12), reads the Score Waterfall, and chooses **Mark spam** with a reason.
5. Requests stay recoverable; the sender can be added to the blocklist (P17); everything is audited.

### FL4 Stuck form floods the system
1. A genuine customer's form retries and creates 30 near-identical requests.
2. Identical retries with the same idempotency key collapse automatically.
3. At 25 near-identical requests in 60 minutes, the **flood rule** holds the surplus copies and keeps the first as the canonical Yellow request.
4. The admin opens P09, sees the group under the canonical request, and releases or closes surplus copies in bulk after confirmation.
5. The customer receives one acknowledgement.

### FL5 Agent handles a request
1. Agent opens **P06**; the default sort is priority; picks the top item or an item from the **urgent-review lane**.
2. On **P07** the agent reads the thread, the Priority panel and SLA timer.
3. Presses **Assign** (to self), then **Reply**; the composer fills a suggested draft; the safety checklist shows passes.
4. Presses **Send**; the message is delivered once; the timeline shows "Reply sent".
5. After resolution the agent sets status Resolved; if the customer replies, the thread reopens and is re-scored.

### FL6 Admin override
1. Admin opens a Red request in **P07** and reviews the Score Waterfall.
2. Presses **Override colour**, picks the new colour and a reason (C28).
3. `POST /requests/{id}/override` stores the override; the original assessment is untouched.
4. The effective colour changes, the request joins the right queue, the reply policy is re-evaluated, an audit entry is written, and Undo is offered for 10 seconds.

### FL7 Draft approval
1. The policy engine cannot auto-send (Yellow with an uncertain answer), so it creates a draft in **P10**.
2. An agent opens the draft, checks the source card and Safety Gate checklist, edits if needed.
3. Presses **Approve and send**; the outbound service sends with an idempotency key.
4. The result appears in the thread and in the audit trail with the approver's name.

### FL8 Change scoring configuration safely
1. Admin opens **P15** and creates a draft from the active version.
2. Edits points or thresholds; live validation blocks invalid values.
3. Presses **Simulate**; the panel shows how many recent requests change colour and warns about new Red items for verified customers.
4. Presses **Submit for approval**.
5. A **different** admin reviews the diff (C37) and approves.
6. Admin presses **Activate**; the new version applies to new requests; **Rollback** is available.

### FL9 Kill switch
1. Admin notices wrong replies; opens **P13** (or the banner link) and presses **Kill switch**.
2. Confirms; the setting is saved; every instance stops auto-sends within seconds.
3. The banner "Auto-reply is OFF" appears for all staff; intake and scoring continue.
4. Admin fixes the template, re-tests in test mode, then turns auto-reply on again at the chosen stage. All steps are audited.

### FL10 Customer follow-up on a held request
1. The customer opens **P04**, sees a neutral "We're reviewing your request" message.
2. They press **Contact support** (or send a follow-up message that adds new information).
3. Staff are notified; the follow-up is linked to the thread and re-scored.
4. An admin releases the request if it is genuine; the thread then continues normally.

### FL11 Triage session
1. A lead opens **P08**, chooses the Review queue.
2. For each item presses `1`, `2`, `3`, `4`, `L` or `S`; reasons are chosen with one key where required.
3. A mistaken decision is undone with `Z` within 10 seconds.
4. At the end a summary shows counts per decision; all actions are in the audit log.

---

## 7. Data the screens need (API mapping)

The Architecture Design section 10 defines the core endpoints. The pages above also need these additions.

| Page | Endpoints used | Additions needed |
|---|---|---|
| P01 | Sign-in, sign-out, session | `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`, password reset |
| P02 | `POST /requests` | Upload endpoint for attachments with scan status |
| P03, P04 | Customer-scoped list and thread | `GET /my/requests`, `GET /my/requests/{ref}`, `POST /my/requests/{ref}/messages`, `POST /my/requests/{ref}/human` |
| P05 | `GET /analytics/overview` | Urgent-review and held-alert lists |
| P06 | `GET /requests`, row action endpoints | Bulk action endpoint with counts; export stream |
| P07 | `GET /requests/{id}`, `/assessment`, override, release, mark-spam, restore, links, reassess, reply-drafts, replies | Notes endpoint, safety-check endpoint |
| P08 | Same as P07 | Next-item endpoint for a queue |
| P09 | `GET /requests?colour=RED`, release, override, mark-spam | Held summary, QA sample |
| P10 | `GET /drafts`, approve, reject | Drafts list endpoint |
| P11 | `GET /groups`, links | Groups endpoints (merge, split, set canonical) |
| P12 | `GET /campaigns` | Cluster endpoints and bulk actions |
| P13 | `GET` and `PUT /admin/automation-settings` | Test (dry run) endpoint, shadow comparison endpoint |
| P14 | Templates and articles | CRUD, submit, approve, retire |
| P15 | `GET` and `POST /admin/config` | Simulate, approve, activate, rollback, diff |
| P16 | Calibration runs | Dataset upload, run, compare |
| P17 | Lists | CRUD with import and export |
| P18 | `GET /analytics/overview` | Time-series and quality endpoints |
| P19 | Audit | `GET /audit` with filters and export |
| P20 | Settings | Users, teams, SLA, intents, retention |

Every endpoint enforces the role and object-level checks from the Architecture Design section 10.

---

## 8. Non-functional requirements for the interface

| Area | Requirement (initial targets) |
|---|---|
| Performance | List first paint under 1.5 s at typical volume; interactions respond within 200 ms; table virtualisation above 200 rows |
| Reliability | A failed panel never breaks the whole page; retry on every error state; no data loss on network failure in P02 |
| Accessibility | WCAG 2.1 AA; automated axe checks in tests; manual keyboard and screen reader pass on P02, P06, P07, P09 |
| Browser support | Latest two versions of Chrome, Edge, Firefox and Safari |
| Responsiveness | Customer pages fully responsive; staff pages usable down to tablet width |
| Security | Escape all customer content; content-security policy; CSRF protection; no secrets in the browser; idle timeout for staff; no personal data in analytics events |
| Privacy | Customers never see risk data; staff see only what their role allows; redact personal data in audit metadata |
| Internationalisation | Text externalised; dates in user time zone; right-to-left ready layouts (later) |
| Observability | Front-end error reporting with correlation IDs; anonymous performance metrics |

---

## 9. Front-end structure and developer guidance

### 9.1 Suggested folder layout
```
src/
  app/            routes, guards, providers, layout (C01 to C06)
  api/            typed client, interceptors (correlation ID, idempotency key), endpoints
  components/     shared UI (C07 to C47)
  features/
    submit/       P02, P03, P04
    requests/     P05, P06, P07, P08, P09, P11
    replies/      P10, P13, P14 and reply components (C32 to C35)
    admin/        P12, P15, P16, P17, P19, P20
    analytics/    P18
  hooks/          useRequests, useAssessment, usePolling, useUndo
  state/          UI state (sidebar, filters in URL), session
  i18n/           strings
  tests/          component, integration and end-to-end tests
```

### 9.2 Principles
- **Server state** (requests, assessments) comes from the API with caching and refetching; **filters live in the URL** so views are linkable.
- **Optimistic updates** only for reversible actions (assign, link); consequential actions wait for the server.
- **Idempotency:** generate keys client-side for create and send actions; disable buttons while pending.
- **Permissions:** hide what a role cannot do and also rely on the server to refuse it.
- **Error handling:** every request shows loading, empty and error states; errors show the correlation ID.
- **Polling:** only while the tab is visible; show "N new items" rather than moving rows.

### 9.3 Testing
- **Component tests** for badges, table, dialogs, composer and checklist.
- **Accessibility tests** with automated checks plus manual keyboard and screen-reader runs.
- **End-to-end tests** for FL1 to FL9 using seeded data (Playwright or similar).
- **Contract tests** against the API schema; **visual checks** for the three colour states.
- Link tests to the Implementation Plan test IDs where relevant (for example T11 override, T24 unsafe reply blocked, T25 data isolation).

### 9.4 Analytics events (no personal data)
Page viewed, filter applied, action performed (type only), override reasons chosen, safety check failures, time to first action on a request.

---

## 10. Suggested UI build order

| Milestone | Deliverable | Pages and components |
|---|---|---|
| M1 | Shell, login, route guards, design tokens, status badges | P01, P21, C01 to C10 |
| M2 | Submit flow and request list | P02, P05 (basic), P06, C16 to C21, C45 to C47 |
| M3 | Request detail with score waterfall and actions | P07, C11, C22 to C28 |
| M4 | Held queue, groups, lists and audit | P09, P11, P17, P19, C23, C44 |
| M5 | Priority, urgent lane, timers | P05 complete, C08, C09, C12, C15 |
| M6 | Auto-reply: composer, safety checklist, drafts, templates, control centre | P10, P13, P14, C32 to C35, C39, C40 |
| M7 | Configuration and settings | P15, P20, C36, C37 |
| M8 | Customer pages and analytics | P03, P04, P18, C13, C14 |
| M9 | Innovations: Triage Mode, Simulator, Calibration Lab, Campaign Radar, shadow comparison | P08, P12, P16, C38 |

If time is short, deliver M1 to M6 for a complete essential-solution demo, then add M9 items in this order: Score Waterfall (already in M3), Triage Mode, Simulator.

---

## 11. Demo and seed data for building and testing

| Item | Details |
|---|---|
| Users | One customer, one agent, one lead, two admins (needed for maker-checker) |
| Requests | At least 40: scenarios E1 to E7 from the Implementation Plan section 4.5, plus incomplete requests, a sensitive refund request, a customer asking for a human, an urgent Yellow P1, and a rude but genuine complaint |
| Groups | One group of 3 similar messages, one flood group (about 25 copies) |
| Campaign | One cluster of 10 near-identical promotional messages from different accounts |
| Templates | Acknowledgement, clarification, safe acknowledgement, handoff, duplicate-group note (approved), plus one draft |
| Configuration | `rules-v1` active and one draft for the simulator |
| Lists | A few blocklist and allowlist entries |
| Golden mini-set | About 60 labelled items for the Calibration Lab |

Clearly label all demo data as synthetic.

---

## 12. Traceability

| Feature | Pages | Key components | Tests |
|---|---|---|---|
| E1, E2 colour and score | P06, P07, P15 | C07, C10, C11, C36 | T01, T04, T29, T30 |
| E3 rate limiting | P02, P15 | C45, C46 | T26 |
| E4, E5 duplicates and monitoring | P06, P07, P11 | C21, C22, C23 | T02, T03, T08 |
| E6 spam detection | P07, P12, P17 | C11, C10 | T04, T06, T07 |
| E7 history | P04, P07 | C22, C24 | T30 |
| E8 override | P07, P08, P09 | C28 | T11 to T14 |
| E9, E10 priority and dashboard | P05, P06 | C08, C09, C16, C17 | T15 |
| E11 held, never deleted | P09 | C23, C28 | T14 |
| E12 auto-reply | P10, P13, P14 | C32 to C35, C39 | T16 to T24, T27 |
| E13 audit | P19 | C44 | T11 |
| E14 access | all | C06 | T25 |
| E15 submission | P02 | C45 to C47 | T26 |
| E16 analytics | P18 | C13, C14 | n/a |
| I1 to I15 | See section 1.2 | See component catalogue | See Implementation Plan section 10 |

---

## 13. Definition of done and open questions

### 13.1 Definition of done (interface)
- [ ] Every page in section 2.1 for the chosen release exists with loading, empty, error and permission states.
- [ ] Every button in this specification has an icon (where listed), a tooltip or label, a disabled state and a loading state.
- [ ] Risk and priority are shown as text and icon as well as colour.
- [ ] Consequential actions confirm; reasons are mandatory where specified.
- [ ] No page offers a delete control for customer requests.
- [ ] Customers never see risk scores, colours or reason codes.
- [ ] Flows FL1 to FL9 pass end-to-end tests on seeded data.
- [ ] Accessibility checks and keyboard walkthroughs pass on P02, P06, P07, P09.
- [ ] Kill switch visible and working; shadow mode available before any automatic sends.
- [ ] Documentation updated: this specification, the Implementation Plan and the Architecture Design agree.

### 13.2 Open questions for the team
1. Which channels launch first (web form only, or email and API too)?
2. Are customers signed in, anonymous or both on P02?
3. Which categories are sensitive and need human-only replies?
4. Is a second factor required for staff sign-in?
5. Do customers get a status page (P03, P04) in the first release?
6. Which languages and time zones must the interface support?
7. Will this be embedded in an existing helpdesk, which would change the shell and sign-in pages?
8. Who approves templates and who owns the golden dataset?
