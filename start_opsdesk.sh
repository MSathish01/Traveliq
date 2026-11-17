#!/usr/bin/env bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

echo "==============================================================================="
echo "                OPSDESK - INTEGRATED STARTUP LAUNCHER"
echo "==============================================================================="
echo ""

echo "[1/3] Ensuring database schema and seeds are loaded..."
python3 -m opsdesk.seed.generate_seed --fast || python -m opsdesk.seed.generate_seed --fast || true

echo ""
echo "[2/3] Starting FastAPI Backend on http://localhost:8000 ..."
uvicorn opsdesk.backend.app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

echo ""
echo "[3/3] Starting Vite Frontend on http://localhost:5173 ..."
(cd opsdesk/frontend && npm run dev) &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT INT TERM

echo ""
echo "==============================================================================="
echo "  OpsDesk is now running!"
echo "==============================================================================="
echo "  Frontend Web App:  http://localhost:5173"
echo "  Backend OpenAPI:   http://localhost:8000/docs"
echo ""
echo "  Demo Credentials (Password: DemoOpsDesk2026!):"
echo "    * Requester:  requester@northstar.example.test"
echo "    * Agent:      agent1@opsdesk.example.test"
echo "    * Emergency:  em1@opsdesk.example.test"
echo "    * Team Lead:  lead@opsdesk.example.test"
echo "    * Admin:      admin@opsdesk.example.test"
echo "==============================================================================="
echo "Press Ctrl+C to stop all servers."
echo ""

wait
