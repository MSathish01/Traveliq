@echo off
TITLE OpsDesk - Next-Gen Travel Operations Platform
echo ===============================================================================
echo                 OPSDESK - INTEGRATED STARTUP LAUNCHER
echo ===============================================================================
echo.

cd /d "%~dp0"

echo [1/3] Ensuring database schema and seeds are loaded...
python -m opsdesk.seed.generate_seed --fast
if %ERRORLEVEL% neq 0 (
    echo [WARNING] Seed script reported an issue or Python environment needs setup.
)

echo.
echo [2/3] Launching FastAPI Backend on http://localhost:8000 ...
start "OpsDesk Backend (FastAPI)" cmd /k "cd /d %~dp0 && uvicorn opsdesk.backend.app.main:app --reload --host 0.0.0.0 --port 8000"

echo.
echo [3/3] Launching Vite Frontend on http://localhost:5173 ...
start "OpsDesk Frontend (Vite)" cmd /k "cd /d %~dp0opsdesk\frontend && npm run dev"

echo.
echo ===============================================================================
echo   OpsDesk is now running!
echo ===============================================================================
echo   Frontend Web App:  http://localhost:5173
echo   Backend OpenAPI:   http://localhost:8000/docs
echo.
echo   Demo Credentials (Password: DemoOpsDesk2026!):
echo     * Requester:  requester@northstar.example.test
echo     * Agent:      agent1@opsdesk.example.test
echo     * Emergency:  em1@opsdesk.example.test
echo     * Team Lead:  lead@opsdesk.example.test
echo     * Admin:      admin@opsdesk.example.test
echo ===============================================================================
echo.
pause
