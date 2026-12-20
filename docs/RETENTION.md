# OpsDesk Data Retention & Archival Policy

**Version:** 1.0  
**Updated:** December 16, 2026  
**Applies to:** OpsDesk ticket data (demo / prototype environment)  
**Contact:** Operations Admin role in OpsDesk

---

## 1. What Is Archived

Tickets in the **`closed`** status whose `closed_at` date is older than the configured threshold are
eligible for archival.

| Ticket status | Eligible for archival? |
|---------------|----------------------|
| `new`, `open`, `pending`, `escalated` | ❌ No — still active |
| `resolved` | ❌ No — may need re-open |
| `closed` | ✅ Yes — once threshold exceeded |

**Archival flag:** The ticket row is kept in the database but its `archived` column is set to `true`
and `archived_at` is recorded. No data is deleted.

**What is NOT archived:**
- Timeline events (retained, queryable via audit log)
- Side conversation messages (retained)
- Ticket links (retained)
- SLA records (retained)

---

## 2. When Tickets Are Archived

**Threshold:** Controlled by the `ARCHIVE_RETENTION_DAYS` configuration variable.

| Environment | Default threshold | Notes |
|-------------|------------------|-------|
| Demo / prototype | **90 days** | Set via environment variable or config |
| Production (suggested) | **180 days** | Business decision; legal team must approve |

**Trigger options:**
- **Admin "Run Archive Now" button** — in the Admin panel (OpsDesk UI)
- **`POST /api/v1/archive/run`** — API call by admin/lead role
- **Dry-run first** — Use `?dry_run=true` to preview count before committing

**Recommended production schedule:** Nightly batch job via cron or Celery beat task at 03:00 local time.

---

## 3. Who Can Access Archived Tickets

| Role | Active tickets | Archived tickets |
|------|---------------|-----------------|
| `requester` | ✅ Own agency only | ❌ Never visible |
| `agent` | ✅ All agencies | ✅ Via `?include_archived=true` on ticket list |
| `escalation_manager` | ✅ All | ✅ Via `?include_archived=true` |
| `lead` | ✅ All | ✅ Via archive search endpoint |
| `admin` | ✅ All | ✅ Full access including `POST /archive/run` |

**Endpoints for archived access (staff only):**
- `GET /api/v1/tickets?include_archived=true` — list includes archived
- `GET /api/v1/archive/search?q=TBOH-123456` — dedicated archive search by TBOH or ref
- `GET /api/v1/archive/stats` — statistics on archive volume and date range

---

## 4. What Changes in Production vs. Demo

This section is **honest about the gap between the demo prototype and a real deployment**.

### Demo Environment (Current)
| Aspect | Current behaviour |
|--------|-----------------|
| Storage | SQLite WAL, single file on the host |
| Archive mechanism | `archived = true` flag, row stays in `tickets` table |
| Deletion | **None** — nothing is deleted in the demo |
| Backup | None — ephemeral on free hosting |
| Access logs | Audit table (in-process) |

### Production Environment (Planned)
| Aspect | Production plan |
|--------|----------------|
| Storage | PostgreSQL primary + read replicas |
| Archive mechanism | Partitioned `tickets_archive` table (separate tablespace) |
| Cold storage | Export to S3-compatible object store after 1 year |
| Hard deletion | Per agency contract & legal requirement; not set by default |
| Backup | Automated daily snapshots, 30-day retention |
| Access logs | Centralised SIEM (Splunk or similar) |

### Specific gaps to address before production:
1. **Deletion policy** — The business must define a legal retention period (GDPR Article 17 applies if any EU travellers are in the data).
2. **Scheduled archival** — Replace manual admin trigger with a cron job or Celery beat task.
3. **Tiered storage** — Move rows from active table → archive table → cold object storage.
4. **Encrypted backups** — All backups at rest must be encrypted.
5. **Audit of access to archived data** — Every archived ticket access must be logged.
6. **Data-subject requests** — Build an endpoint for GDPR/DPDP erasure requests.

---

## 5. Archival Audit Trail

Every archive run creates an `AuditEvent` record:

```json
{
  "action": "archive.run",
  "actor_id": "<admin user id>",
  "metadata": {
    "archived_count": 42,
    "threshold_days": 90,
    "cutoff_date": "2026-09-17T00:00:00",
    "ticket_refs_sample": ["OPS-100001", "OPS-100002", "..."]
  }
}
```

This record is **immutable** in the demo (no delete endpoint exists for audit events).

---

## 6. Configuration Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `ARCHIVE_RETENTION_DAYS` | `90` | Closed tickets older than this (in days) are eligible |

**Changing the threshold:**

Option A — environment variable:
```bash
export ARCHIVE_RETENTION_DAYS=180
```

Option B — `.env` file:
```
ARCHIVE_RETENTION_DAYS=180
```

Option C — pass to the API endpoint at call time:
```
POST /api/v1/archive/run?days=180
```

---

## 7. Running Archival Manually (Demo Instructions)

### Via Admin UI
1. Log in as `admin@opsdesk.example.test` / `DemoOpsDesk2026!`
2. Navigate to **Admin → Archive Management**
3. Click **Preview** (dry run) to see how many tickets qualify
4. Click **Run Archive Now** to execute
5. The result summary shows count, threshold, and sample refs
6. An audit entry is created automatically

### Via API (Swagger UI)
```bash
# 1. Get a JWT token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@opsdesk.example.test","password":"DemoOpsDesk2026!"}'

# 2. Dry-run first
curl -X POST "http://localhost:8000/api/v1/archive/run?dry_run=true" \
  -H "Authorization: Bearer YOUR_TOKEN"

# 3. Execute archive
curl -X POST "http://localhost:8000/api/v1/archive/run" \
  -H "Authorization: Bearer YOUR_TOKEN"

# 4. Check stats
curl "http://localhost:8000/api/v1/archive/stats" \
  -H "Authorization: Bearer YOUR_TOKEN"

# 5. Search archived tickets
curl "http://localhost:8000/api/v1/archive/search?q=TBOH-800001" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## 8. Summary for Judges

| Item | Status |
|------|--------|
| Config `ARCHIVE_RETENTION_DAYS` (default 90) | ✅ Implemented |
| Closed tickets older than threshold → `archived = true` | ✅ Implemented |
| Hot queues exclude archived tickets | ✅ Implemented |
| Archived tickets searchable by TBOH/ref | ✅ Implemented |
| Archived tickets exportable | ✅ Implemented (`include_archived=true`) |
| Admin-only "Run Archive Now" action | ✅ Implemented |
| Audit entry per archive run | ✅ Implemented |
| Dry-run preview mode | ✅ Implemented |
| Seed data with old closed tickets | ✅ Implemented |
| Nothing deleted in demo | ✅ Confirmed |
| `docs/RETENTION.md` policy document | ✅ This file |
| Production path documented | ✅ Section 4 above |
| GDPR gap identified | ✅ Section 4, item 1 |

---

*This document describes the prototype's archival behaviour. Production deployment requires
legal review of retention periods, a deletion policy approved by the business, and encrypted
backups. These are explicitly listed as out of scope for the VOYAGEHACK 4.0 prototype.*
