#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

echo "========================================"
echo "  Starting OpsDesk Development Services "
echo "========================================"

if [ ! -d "$BACKEND_DIR/.venv" ]; then
    echo "[OpsDesk] Creating Python virtualenv..."
    python3 -m venv "$BACKEND_DIR/.venv"
    "$BACKEND_DIR/.venv/bin/pip" install -r "$BACKEND_DIR/requirements.txt"
fi

echo "[OpsDesk] Starting Backend on http://127.0.0.1:8000..."
cd "$ROOT_DIR/.."
"$BACKEND_DIR/.venv/bin/python" -m uvicorn opsdesk.backend.app.main:app --host 127.0.0.1 --port 8000 --reload &
BACKEND_PID=$!

trap "kill $BACKEND_PID 2>/dev/null || true" EXIT

echo "[OpsDesk] Starting Frontend on http://localhost:5173..."
cd "$FRONTEND_DIR"
npm run dev
