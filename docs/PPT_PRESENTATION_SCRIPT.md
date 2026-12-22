# OpsDesk — 10-Slide PPT Presentation Script (VOYAGEHACK 4.0 Round 2)

**Team:** Travel Mate (Gedala Naga Sai Surendra, M. Sathish, Nichenametla Rishitha, Chibuike Ekpete)  
**Target length:** ~3 min 15 sec · **Tone:** Clear, calm, confident, honest, jury-friendly

---

### Slide 1 — Cover: OpsDesk Travel-Aware Ticketing
> Hello judges, we are Team Travel Mate, and this is **OpsDesk: Travel-Aware Ticketing** — our Round 2 prototype for VOYAGEHACK 4.0. B2B travel support isn't like generic customer support: a refund dispute two hours before check-in cannot sit behind a routine name change nine days away. OpsDesk connects scattered tickets, tracks real journey deadlines, and gives every agent clear ownership from day one.

### Slide 2 — The Problem: Six Key Gaps
> Traditional ticketing systems focus on the ticket, not the traveller's journey. We identified six key gaps. First, fragmented context splits one customer across email, WhatsApp, and phone. Second, travel-unaware prioritization lets arrival order bury an urgent check-in deadline. Third, delayed visibility creates hours of dead time before anyone acts. Fourth, supplier conversations and transfers lose critical context. Fifth, manual routing piles work onto one overloaded agent. And sixth, export limits stop at 3,000 rows, blocking managers from pulling full operational data.

### Slide 3 — Brief Alignment: MVP-1 to MVP-7
> Every single requirement from MVP-1 through MVP-7 is built and working in our prototype. Context-rich tickets store TBOH, agency, intent, check-in, and Last Cancellation Date. Scored routing goes beyond FIFO with five queue views plus the Escalation Manager queue. Side conversations keep explicit recipients and internal notes isolated across transfers. Travel-aware SLA windows warn at 75% and breach at 100%. Themes surface repeat patterns, keyset exports remove the 3,000-row cap, and five roles — Requester, Agent, Escalation Manager, Team Lead, and Admin — enforce strict role and agency isolation, backed by automated tests.

### Slide 4 — System Architecture & Tech Stack
> Our architecture is intentionally simple, layered, and cost-effective. The browser app runs React 18, TypeScript, and Tailwind CSS, talking over REST to modular FastAPI services with SQLAlchemy and Alembic. Today we run SQLite for the demo with a clear PostgreSQL migration path for production. Layer four runs explainable, rule-based automation — no black-box ML and no paid external AI APIs. That keeps estimated hosting near zero point zero zero three four dollars per ticket, compared with roughly 165 dollars per agent per month on typical commercial baselines.

### Slide 5 — Full Context & Smart Suggestions
> Here is the live OpsDesk ticket workspace. On the left, you see our actual running application; on the right, the logic behind it. Rules link related cases using TBOH and intent — for example, linking OD-1047 and OD-1063 to main ticket OD-1042. "Story so far" is built strictly from stored ticket fields, so nothing is ever hallucinated or invented. Duplicate detection shows a rule-based score and reason, and suggested replies are always confirmed and edited by the agent before sending. What makes this stand out is Case Memory, Thread Passport, Save Window, and Replay.

### Slide 6 — Smart Routing & Workload Balancing
> Capacity-aware routing is built today, with advanced balancing on our roadmap. Instead of first-in, first-out, every incoming ticket is evaluated for intent, linked context, and trip urgency — then scored with configurable default weights: 40 for region, 25 for availability, 20 for capacity, and 15 for skill. Ties go to lower load, then lower agent ID, and agents see five operational queues plus the Escalation Queue with the exact routing reason stored. In our synthetic replay benchmark, OpsDesk cut SLA breaches from 67 down to 18 — a 73.1% reduction — and reduced average wait time by 64.3%.

### Slide 7 — Safe Supplier Threads & Transfers
> Supplier communication is where mistakes get expensive. In OpsDesk, each supplier thread lives inside the customer case with explicit recipients. Internal notes stay inside OpsDesk and are never sent externally, while outbound delivery status is simulated cleanly from queued to sent to delivered. When a ticket is transferred, our Transfer Review checks every recipient before and after: external supplier addresses stay unchanged, role-bound recipients re-resolve to the new owner, and personal colleague notes are flagged. Nothing changes until the agent explicitly confirms.

### Slide 8 — Early Warnings & Smart Intake
> Our SLA engine scales target windows using the earliest of check-in or Last Cancellation Date — from 1x beyond seven days, down to 0.25x within 24 hours. Tickets turn at-risk at 75% and breached at 100%, giving teams early warnings inside the Escalation Desk, shown live on the left. Below that, Smart Intake scores every incoming request before save — web form is live, while email, WhatsApp, and phone are simulated. Missing fields are flagged, uncertain intents fall back to "other", and our Smart Intake Gate sorts requests into green accepted, yellow review, or red held — never silently deleting a real customer issue.

### Slide 9 — Insights, Scaling & Measured Results
> Everything shown here is backed by our reproducible measurement script run on synthetic data on December 20, 2026. Keyset streaming exports run at 8,072 rows per second with constant memory and no 3,000-row cap. Linkage achieves 100% precision with 29.7% recall and zero false links. Intent accuracy reaches 60% at the 0.50 confidence threshold, and SLA state tracking hits 100% accuracy across the simulated clock. Ninety backend pytest tests and 28 frontend Vitest tests pass on GitHub Actions CI. We also state our limitations honestly: results use synthetic test data, and production-scale load still requires real-world deployment testing.

### Slide 10 — Status, Roadmap & AI Usage
> To wrap up: Stage 1 is built and live across all seven MVPs, Stage 2 covers operational hardening like scheduled archival and production reporting, and Stage 3 outlines live channel connectors, webhooks, and PostgreSQL scaling. Our rollout starts with one ops desk in shadow mode for two weeks, measuring SLA and wait-time impact before expanding. Every recommendation is rule-based with a human always confirming — nothing is merged or sent automatically. Scan the QR code or visit opsdesk-traveli.vercel.app to try all five demo roles live, check our GitHub repo, and watch the live app demo. Thank you for watching — we are Team Travel Mate.
