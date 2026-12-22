# OpsDesk: System Assumptions & Defaults

As defined in Section 3.5 of the OpsDesk Implementation Plan, the following assumptions and operational defaults are established for the platform from Day 1.

| Dimension | Default / Assumption | Rationale |
|---|---|---|
| **TBOH Pattern** | `^TBOH-\d{6}$` (e.g., `TBOH-100245`) | Configurable regex. Allows agency/booking reference matching across multi-channel tickets. |
| **LCD Definition** | Last Cancellation Date (Trip Deadline) | Treated as the travel deadline date for cancellation/refund eligibility calculation. |
| **Intent Taxonomy** | 10 canonical intents: `refund`, `cancellation`, `amendment`, `voucher_confirmation`, `payment_issue`, `inventory_sync`, `supplier_issue`, `check_in_issue`, `special_request`, `other` | Pre-calibrated taxonomy mapped to travel booking lifecycles; supports manual override. |
| **Theme Taxonomy** | 8 root themes: `refund delay`, `inventory sync`, `special request`, `payment failure`, `voucher issue`, `cancellation policy`, `supplier no response`, `other` | Rule-based and manual theme clustering for operations backlog & product feedback. |
| **Priority Levels** | `urgent`, `high`, `normal`, `low` | Standard 4-tier operational priority. Can be influenced by intent or near check-in/LCD. |
| **SLA Resolution Windows** | Urgent: 4h, High: 8h, Normal: 24h, Low: 48h | Base windows configurable per tenant. |
| **Proximity Multipliers** | <24h: 0.25x, <72h: 0.5x, <7d: 0.75x, >=7d: 1.0x | Applies to the earlier of `check_in_at` or `lcd_at` with a 30-minute floor. |
| **SLA States** | On Track (<75%), At Risk (75-99%), Breached (>=100%) | Visual cues and proactive queue sorting based on SLA consumption. |
| **Agent Availability & Calendars** | Simulated shifts, statuses (`online`, `away`, `offline`), regional holiday calendars | Enables predictable, reproducible evaluation of routing and SLA computation. |
| **Authentication & Tenancy** | Demo authentication with signed bearer tokens; single TBO organization with agency multi-tenancy | Requester accounts are strictly partitioned to their `agency_id`; internal staff see queues across agencies. |
| **Data Realism** | 100% synthetic seed data | Completely compliant with privacy requirements; synthetic seeds model real operational patterns. |
