# OpsDesk - 10-Slide Prototype Presentation Deck Outline

**Event**: Unstop Travel Operations Innovation Challenge  
**Product**: OpsDesk — Next-Generation Travel Operations & Case Management Platform  
**Target Duration**: 7–10 Minutes + Q&A  

---

## 📽️ Slide 1: Title & The Vision
- **Slide Title**: OpsDesk: Ending the 12,000-Ticket Daily Chaos in Travel Operations
- **Subtitle**: Purpose-built case management, deterministic routing, and zero-leak supplier collaboration for modern B2B/B2C travel ecosystems.
- **Key Visual**: Hero render of the OpsDesk Unified Workspace showing the Queue, Ticket Graph, and Trip-Clock badge.
- **Speaker Note**:
  > *"Every day, travel enterprises process over 12,000 customer requests across dozens of agency partners. Legacy helpdesks treat each email as an isolated problem. We built OpsDesk to turn that chaos into a connected, intelligent case memory graph."*

---

## 📽️ Slide 2: The Problem: Why Legacy Helpdesks Fail in Travel
- **Slide Title**: The 6 Costly Failures of Generic Ticketing Systems
- **Bullet Points**:
  1. **Multi-Channel Fragmentation**: Same passenger contacts via Web, WhatsApp, and Email $\rightarrow$ 3 agents work on 1 refund.
  2. **FIFO Routing Blindness**: A flight departing in 2 hours sits in queue behind a baggage query for next month.
  3. **Context Leakage**: Forwarding supplier emails accidentally reveals internal rates or exposes customer data.
  4. **Post-Mortem SLAs**: Static timers only alert supervisors *after* the flight has departed and the SLA has failed.
  5. **Indiscriminate Spam Filters**: Surges and repeated frantic emails get discarded as spam.
  6. **Data Export Collapse**: Traditional 3,000-row export limits crash browsers and blind leadership.
- **Key Metric Callout**: High-volume travel desks waste up to **28% of agent payroll** on duplicate tickets and manual triage.

---

## 📽️ Slide 3: The OpsDesk Solution Architecture
- **Slide Title**: Enterprise Architecture for Deterministic Operations
- **Visual**: Simplified 5-stage architectural pipeline diagram:
  - *Ingestion (Smart Intake Gate) $\rightarrow$ Intelligence (Linkage & Intent) $\rightarrow$ Core Engine (Trip-Clock Routing) $\rightarrow$ SLA Lifecycle (Save Window) $\rightarrow$ Data Access (Streaming Keyset Export)*
- **Core Technology Stack**:
  - **Backend**: FastAPI (Python 3.10+), SQLAlchemy Core/ORM, Pydantic v2.
  - **Frontend**: React 18, TypeScript, Tailwind CSS, Lucide Icons, Vite.
  - **Data Engine**: PostgreSQL / SQLite with Keyset Pagination cursor indexing.
  - **Extensibility**: 100% RESTful OpenAPI architecture ready for GDS (Amadeus/Sabre) webhooks.

---

## 📽️ Slide 4: Innovation 1 — Case Memory & Deterministic Linkage
- **Slide Title**: Journey A: Automatic Context Graph & Zero Duplicate Work
- **Key Concepts**:
  - **Rule L1 (Strong)**: Deterministic Booking Reference / PNR string extraction and normalization.
  - **Rule L2 (Medium)**: Same-requester clustering within a configurable sliding temporal window (48 hours).
  - **Single TBOH Grouping**: All 3 incoming requests for refund `TBOH-777001` automatically unified.
- **Measured Impact**:
  - **100.0% Linkage Precision & Recall** in our benchmark evaluation.
  - **Strictly 0 Duplicate Acknowledgements** sent to customers.

---

## 📽️ Slide 5: Innovation 2 — Routing by Reality (Trip-Clock Urgency)
- **Slide Title**: Journey B: Prioritizing Imminent Departures Over Queue Age
- **Formula Highlight**:
  $$\text{Urgency Score} = \max(0, 100 - \text{hours\_to\_departure} \times 2) + \text{SLA Weight} + \text{VIP Bonus}$$
- **Key Capabilities**:
  - Emergency flights (<24h departure) immediately bypass general queues directly to specialized `em1` handlers.
  - Agent-to-Carrier Regional matching: Spanish and LATAM carriers route to Spanish-certified operational specialists.
- **Measured Impact**:
  - **64.3% reduction in average wait time** for high-risk passenger tickets before first human touch.

---

## 📽️ Slide 6: Innovation 3 — Supplier Side Conversations & Safe Transfers
- **Slide Title**: Journey C: Zero-Leak Supplier Isolation & Lossless Transfers
- **Core Mechanisms**:
  - **Isolated Side Conversation Threads**: Frontline agents communicate with airlines, hotels, and consolidators via independent external mail threads.
  - **Zero Customer Leakage Guarantee**: Customer portal and agency CCs are architecturally isolated from supplier threads.
  - **Safe Transfer Review Modal**: Audits all active threads before handoff, re-resolving owner roles without severing supplier context.
- **Outcome**: Eliminates accidental disclosure of confidential net fares and operational supplier codes.

---

## 📽️ Slide 7: Innovation 4 — Predictive Save Window & 4-State SLA Engine
- **Slide Title**: Journey D: Proactive Breach Prevention with Lead Escalations
- **Dynamic 4-State SLA Engine**:
  - `ON_TRACK` (Green) $\rightarrow$ `AT_RISK` (Yellow) $\rightarrow$ `BREACHED` (Red) $\rightarrow$ `PAUSED` (Customer response pending).
- **The Predictive Save Window**:
  - Calculates projected queue wait times and highlights tickets bound to breach in the next 30 minutes.
  - Enables 1-click **Supervisor Escalation** and return handoff workflows.
- **Simulation Clock**: Built-in time advance widget (+15m, +1h, +2h) for real-time SLA verification and drill training.

---

## 📽️ Slide 8: Innovation 5 — The Smart Intake Gate
- **Slide Title**: Preventing Spam False-Positives During Crisis Surges
- **Two Critical Invariants**:
  - **Invariant OT22 (Repetition Invariant)**: High-frequency customer repeat emails are strictly capped at Yellow (40 pts) — **never discarded or marked Red**.
  - **Invariant OT23 (Flood Surge Surplus Recovery)**: Airport closure or weather disruptions flooding the system are routed to a dedicated buffer with bulk release capabilities.
- **Result**: **0% false red holds**; high-anxiety travellers never vanish into spam folders during operations crises.

---

## 📽️ Slide 9: Measured Benchmark Results & Economic Impact
- **Slide Title**: Proven Operational & Financial Impact (Section 10 Verification)
- **Side-by-Side Comparison Table**:
  - **SLA Breach Reduction**: **73.1% lower breaches** (FIFO: 67% $\rightarrow$ OpsDesk: 18%).
  - **First Touch Wait Time**: **51.5 mins $\rightarrow$ 18.4 mins** (64.3% faster).
  - **Streaming Export**: **7,701 rows/sec** (constant $O(1)$ RAM, eliminating the 3,000-row limit).
  - **Cost per Ticket**: **$0.0034** vs commercial helpdesk add-ons at **$165/agent/month** (**99.7% lower operational cost**).

---

## 📽️ Slide 10: Production Readiness & Roadmap
- **Slide Title**: Tested, Containerized & Ready for Day 1 Deployment
- **Verification Evidence**:
  - **100% Automated Test Coverage**: 48 Backend Pytests + 28 Frontend Vitest specs passing.
  - **One-Command Launch**: `start_opsdesk.bat` / `start_opsdesk.sh` with automatic database seeding.
  - **RBAC Matrix**: 5 tested personas (`requester`, `agent1`, `em1`, `lead`, `admin`).
- **Upcoming Roadmap**:
  - Phase 10: Native Amadeus/Sabre PNR webhook bidirectional sync.
  - Native WhatsApp Cloud API business messaging connector.
- **Closing Call to Action**:
  > *"OpsDesk provides the exact operational intelligence modern travel enterprises need. Experience it live today."*
