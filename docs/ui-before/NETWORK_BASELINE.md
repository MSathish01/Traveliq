# OpsDesk Network Calls Baseline (Phase 0)

Recorded prior to any UI/UX light-theme visual polish on branch `ui/light-theme-polish`.
Used in Phase 5 to prove zero API/hook/data-flow changes occurred.

| Screen / Component | File | Network Calls Made |
|---|---|---|
| **Sign-in & App Shell** | `src/App.tsx` | `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `POST /api/v1/auth/logout`, `GET /health`, `POST /api/v1/tickets`, `POST /api/v1/intents/suggest` |
| **My Tickets** | `src/tickets/TicketList.tsx` | `GET /api/v1/tickets`, `GET /api/v1/tickets/changes?updated_since=...` (4s poll) |
| **Ticket Detail** | `src/tickets/TicketDetailView.tsx` | `GET /api/v1/tickets/{id}`, `GET /api/v1/tickets/{id}/timeline`, `GET /api/v1/tickets/{id}/links`, `GET /api/v1/tickets/{id}/suggested-links`, `GET /api/v1/sla/tickets/{id}`, `GET /api/v1/tickets/{id}/themes`, `POST /api/v1/tickets/{id}/themes`, `DELETE /api/v1/tickets/{id}/themes/{themeId}`, `POST /api/v1/tickets/{id}/escalation/return`, `PATCH /api/v1/tickets/{id}/status`, `POST /api/v1/tickets/{id}/links`, `DELETE /api/v1/tickets/{id}/links/{linkId}`, `POST /api/v1/tickets/{id}/unassign`, `POST /api/v1/routing/tickets/{id}/route` |
| **Case Memory & Story** | `src/tickets/CaseMemoryCard.tsx` | `GET /api/v1/intake/tickets/{id}/story`, `GET /api/v1/intake/tickets/{id}/case-memory` |
| **Side Conversations & Transfer** | `src/conversations/SideConversationsCard.tsx`, `TransferTicketDialog.tsx` | `GET /api/v1/conversations/tickets/{id}`, `POST /api/v1/conversations/tickets/{id}`, `POST /api/v1/conversations/{id}/messages`, `POST /api/v1/conversations/{id}/recipients`, `DELETE /api/v1/conversations/{id}/recipients/{recId}`, `GET /api/v1/conversations/{id}/recipients/check`, `POST /api/v1/conversations/outbox/{id}/retry`, `GET /api/v1/users`, `POST /api/v1/tickets/{id}/transfer` |
| **Queues & Triage** | `src/queues/QueuesView.tsx` | `GET /api/v1/queues`, `GET /api/v1/tickets/changes?updated_since=...` (4s poll) |
| **Escalation Desk / Lead Dashboard** | `src/dashboard/LeadDashboardView.tsx`, `src/sla/SimulationClockWidget.tsx`, `EscalateTicketDialog.tsx` | `GET /api/v1/sla/tickets`, `GET /api/v1/sla/escalations`, `GET /api/v1/dashboard/summary`, `GET /api/v1/routing/workload`, `POST /api/v1/sla/recalculate`, `POST /api/v1/tickets/{id}/escalation/return`, `GET /api/v1/sla/clock`, `POST /api/v1/sla/clock/advance`, `POST /api/v1/sla/clock/reset`, `GET /api/v1/users`, `POST /api/v1/tickets/{id}/escalate`, `GET /api/v1/tickets/changes?updated_since=...` (4s poll) |
| **Insights & Themes** | `src/insights/InsightsView.tsx` | `GET /api/v1/insights/themes`, `GET /api/v1/dashboard/summary`, `PATCH /api/v1/insights/themes/{id}`, `POST /api/v1/insights/themes/{id}/backlog` |
| **Intake Review** | `src/intake/IntakeReviewView.tsx` | `GET /api/v1/intake/items`, `GET /api/v1/admin/cost-analysis`, `POST /api/v1/intake/items/{id}/release`, `POST /api/v1/intake/items/{id}/spam`, `POST /api/v1/intake/items/{id}/override` |
| **Reports & Export** | `src/reports/ReportsView.tsx` | `GET /api/v1/data/export/count`, `GET /api/v1/data/export`, `GET /api/v1/data/archive/search`, `POST /api/v1/data/archive/run` |
| **Archive** | `src/admin/ArchiveView.tsx` | `GET /api/v1/archive/config`, `GET /api/v1/archive/stats`, `GET /api/v1/archive/search`, `POST /api/v1/archive/run` |
| **Users & Demo Personas** | `src/admin/UsersAdminView.tsx` | `GET /api/v1/admin/users`, `GET /api/v1/auth/demo-accounts` |
| **System Configuration** | `src/admin/ConfigView.tsx` | `GET /api/v1/config`, `GET /api/v1/config/history`, `POST /api/v1/config` |
| **Audit Trail** | `src/admin/AuditView.tsx` | `GET /api/v1/audit` |
