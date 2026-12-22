# OpsDesk — 2.5-Minute Demo Video Script (Round 2)

**Live URL:** `https://opsdesk-traveli.vercel.app`  
**Demo password (all roles):** `DemoOpsDesk2026!`  
**Target length:** ~2 min 30 sec · **Format:** 1080p screen recording + voiceover (OBS Studio or Windows Clipchamp)

## Before You Hit Record (30 seconds)
1. Open `https://opsdesk-traveli.vercel.app/health` once so Render is already awake (`{"status":"ok",...}`).
2. Open `https://opsdesk-traveli.vercel.app` in a clean window: press `F11` (full screen), `100%` zoom, hide bookmarks bar, close DevTools.
3. Have a second browser tab ready if you want to show near-real-time queue refresh (~4s polling).

---

## Scene-by-Scene Script

### 0:00 – 0:20 · Hook & Sign-In
- **On screen:** Sign-in page at `https://opsdesk-traveli.vercel.app` showing all 5 one-click demo roles.
- **Voiceover:**
  > "This is OpsDesk — a travel-aware ticketing platform built for B2B travel operations. Legacy helpdesks treat a flight check-in two hours away the same as a routine refund, split repeat contacts across tickets, and risk leaking internal notes to suppliers. Let's walk through all five roles on our live prototype, powered by deterministic rules and synthetic demo data."

### 0:20 – 0:50 · Agency Requester (Strict Isolation)
- **Click:** **Agency Requester** (`requester@northstar.example.test`) → **Sign in**.
- **On screen:** **My tickets** list, then briefly open **New ticket** showing `TBOH`, check-in date, LCD date, and intent.
- **Voiceover:**
  > "Starting as an Agency Requester: every ticket captures the booking reference (`TBOH`), check-in date, and last cancellation date. Strict agency isolation ensures a requester can never view another agency's tickets, exports, or search results."

### 0:50 – 1:30 · Frontline Agent (Context, Routing & Side Conversations)
- **Click:** Sign out → **Frontline Agent** (`agent1@opsdesk.example.test`) → **Queues & Triage**.
- **On screen:** Queue list with check-in / LCD badges, urgency ordering, and SLA status labels. Open one ticket showing **Story So Far** (toggle **Show Sources**), **Linked Cases / Case Memory**, and **Side Conversations**.
- **Voiceover:**
  > "For Frontline Agents, queues are ordered by priority, travel-clock urgency, and age — never naive FIFO. Opening a ticket shows the factual 'Story so far' built strictly from stored database fields, with a sources toggle and linked-case suggestions that agents confirm manually — nothing is auto-merged. Supplier side conversations keep external replies and internal notes completely isolated, with explicit recipients and simulated delivery tracking."

### 1:30 – 1:50 · Escalation Manager (Travel-Aware SLA)
- **Click:** Sign out → **Escalation Specialist** (`em1@opsdesk.example.test`) → **Escalation Desk**.
- **On screen:** Escalated queue with SLA badges (`on track`, `at risk`, `breached`).
- **Voiceover:**
  > "When a trip deadline tightens, our SLA engine scales target windows based on the earliest of check-in or LCD — flagging tickets at risk at 75 percent and breached at 100 percent. Escalation Managers are assigned by region and fewest open escalations, with clear return-to-operations controls."

### 1:50 – 2:10 · Team Lead (Insights, Workload & Save Window)
- **Click:** Sign out → **Team Lead** (`lead@opsdesk.example.test`) → **Insights & Themes**.
- **On screen:** **Tickets by Theme**, **Urgency & Priority Mix**, and **Agent Workload & Capacity** / **Save Window**.
- **Voiceover:**
  > "Team Leads get live, database-backed insights: recurring themes, urgency mix, agent workload and capacity, and the Save Window — surfacing tickets at risk of breaching before it happens. Queues and dashboards stay fresh automatically every few seconds."

### 2:10 – 2:35 · Operations Admin & Results Close
- **Click:** Sign out → **Operations Admin** (`admin@opsdesk.example.test`) → **System Configuration** (quickly show routing weights `40 / 25 / 20 / 15` and SLA multipliers), then flash **Archive Management** or **Reports & Export**.
- **On screen:** Config weights, then back to sign-in or dashboard summary.
- **Voiceover:**
  > "Admins configure routing weights — region 40, availability 25, capacity 20, skill 15 — SLA rules, retention archival, and streaming keyset exports with no 3,000-row cap. In our reproducible benchmark harness, OpsDesk cuts SLA breaches by 73.1 percent versus FIFO, achieves 100 percent linkage precision, and streams exports at over 8,000 rows per second — with all automated tests passing on GitHub Actions CI. Thanks for watching."

---

## Quick Recording Tips (OBS / Clipchamp / AI Voice)
- **Recording:** Windows `Win + G` or **OBS Studio** (`1920×1080`, `30 fps`, MP4).
- **If using an AI voice generator** (ElevenLabs / CapCut TTS / Edge TTS): paste the quoted **Voiceover** blocks in order, export audio, and drop it onto your recorded screen timeline in **Clipchamp** or **CapCut**.
- **Keep it honest:** Note that all accounts and bookings are synthetic, and email delivery / SLA simulation clock are simulated for the prototype.
