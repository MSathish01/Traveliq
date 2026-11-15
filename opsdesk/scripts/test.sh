#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
WORKSPACE_ROOT="$(cd "$ROOT_DIR/.." && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
PYTHON="$BACKEND_DIR/.venv/bin/python"

echo "=========================================="
echo "       Running OpsDesk Test Suites        "
echo "=========================================="

echo -e "\n>>> [1/2] Running Backend Tests (pytest)..."
export PYTHONPATH="$WORKSPACE_ROOT"
"$PYTHON" -m pytest "$ROOT_DIR/backend/tests" -v

echo -e "\n>>> [2/2] Running Frontend Tests (vitest)..."
cd "$FRONTEND_DIR"
npm run test

echo -e "\n=========================================="
echo "       All OpsDesk Tests Passed!          "
echo "=========================================="
