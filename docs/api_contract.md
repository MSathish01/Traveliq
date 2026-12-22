# OpsDesk: API Contract & Engineering Conventions

## 1. REST Standards

- **Base URL:** `/api/v1`
- **Format:** Strict JSON (`application/json`)
- **Interactive Documentation:**
  - Swagger UI: `GET /docs`
  - ReDoc: `GET /redoc`
  - Raw OpenAPI Spec: `GET /openapi.json`
- **Request Tracing:**
  - Every HTTP request receives or inherits an `X-Correlation-ID` header.
  - Every HTTP response returns `X-Correlation-ID` and `X-Process-Time-Ms`.

---

## 2. Standardized Error Envelope

All HTTP 4xx and 5xx errors return a uniform envelope:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Input validation failed",
    "correlation_id": "c7f938d2-45e7-4b72-8874-9842a229a431",
    "details": [
      {
        "field": "tboh",
        "reason": "String should match pattern '^TBOH-\\d{6}$'"
      }
    ]
  }
}
```

### Canonical Error Codes
- `UNAUTHORIZED`: Authentication missing or token expired.
- `FORBIDDEN`: Role lacks permission or requester attempted to access cross-agency data.
- `NOT_FOUND`: Ticket, user, agency, or conversation not found.
- `INVALID_TRANSITION`: Ticket status transition violates state machine rules.
- `VALIDATION_ERROR`: Pydantic payload validation failure.
- `INTERNAL_SERVER_ERROR`: Unhandled exception; correlation ID logged to server tracing.

---

## 3. Cursor Pagination Standard

All list endpoints (`/tickets`, `/queues/{view}`, `/audit`) support cursor pagination:

### Query Parameters
- `limit`: Integer (default: 50, maximum: 1000)
- `cursor`: Opaque cursor string (base64 encoded `id` or composite sort key)
- `direction`: `next` (default) or `prev`

### Response Format
```json
{
  "items": [ ... ],
  "meta": {
    "limit": 50,
    "has_more": true,
    "next_cursor": "eyJpZCI6IDgxMn0=",
    "total_count": 240
  }
}
```

---

## 4. Phase-by-Phase Endpoint Index

| Phase | Path | Method | Description |
|---|---|---|---|
| 0 | `/health` | GET | System health, version & storage engine |
| 0 | `/api/v1/config/taxonomy` | GET | Intents, themes, priorities, statuses |
| 1 | `/api/v1/auth/login` | POST | Authenticate & issue session bearer token |
| 1 | `/api/v1/auth/logout` | POST | Revoke session |
| 1 | `/api/v1/auth/me` | GET | Current user profile, role & agency context |
| 2 | `/api/v1/tickets` | POST | Create ticket with auto-linking & SLA window |
| 2 | `/api/v1/tickets/{id}/status`| POST | Validated status state-machine transition |
| 2 | `/api/v1/tickets/{id}/timeline`| GET | Immutable audit timeline of all events |
| 2 | `/api/v1/intents/suggest` | POST | Rule + heuristic intent classifier |
| 3 | `/api/v1/queues/{view}` | GET | Triage, My Queue, Region, Intent, Linked |
| 3 | `/api/v1/tickets/{id}/assign` | POST | Assign or reassign ticket with reason |
| 4 | `/api/v1/tickets/{id}/conversations` | POST | Create supplier/agency side thread |
| 5 | `/api/v1/tickets/{id}/escalate` | POST | Escalate to Escalation Manager with reason |
| 6 | `/api/v1/insights/themes` | GET | Aggregated themes & sample tickets |
| 6 | `/api/v1/reports/export` | GET | Keyset-streamed CSV export (no row cap) |
