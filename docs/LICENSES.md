# OpsDesk Third-Party Licenses

All runtime and development dependencies in OpsDesk permit commercial use. No external AI/LLM SDKs or restrictive copyleft dependencies are used.

## Backend Dependencies (`opsdesk/backend/requirements.txt`)

| Package | Version Constraint | License | Commercial Use |
|---|---|---|---|
| `fastapi` | `>=0.110,<1` | MIT | Allowed |
| `uvicorn[standard]` | `>=0.27,<1` | BSD-3-Clause | Allowed |
| `pydantic` | `>=2,<3` | MIT | Allowed |
| `pydantic-settings` | `>=2,<3` | MIT | Allowed |
| `sqlalchemy` | `>=2,<3` | MIT | Allowed |
| `alembic` | `>=1.13,<2` | MIT | Allowed |
| `bcrypt` | `>=4,<6` | Apache-2.0 | Allowed |
| `pytest` (dev/test) | `>=8.0.0` | MIT | Allowed |
| `pytest-asyncio` (dev/test) | `>=0.23.0` | Apache-2.0 | Allowed |
| `httpx` (dev/test) | `>=0.27.0` | BSD-3-Clause | Allowed |
| `anyio` (dev/test) | `>=4.3.0` | MIT | Allowed |

## Frontend Dependencies (`opsdesk/frontend/package.json`)

| Package | Version | License | Commercial Use |
|---|---|---|---|
| `react` | `^18.3.1` | MIT | Allowed |
| `react-dom` | `^18.3.1` | MIT | Allowed |
| `lucide-react` | `^1.89.0` | ISC | Allowed |
| `vite` (dev) | `^5.1.6` | MIT | Allowed |
| `typescript` (dev) | `^5.2.2` | Apache-2.0 | Allowed |
| `tailwindcss` (dev) | `^3.4.1` | MIT | Allowed |
| `vitest` (dev) | `^1.4.0` | MIT | Allowed |
| `@testing-library/react` (dev) | `^14.2.2` | MIT | Allowed |
| `jsdom` (dev) | `^24.0.0` | MIT | Allowed |
