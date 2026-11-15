# OpsDesk One-Command Local Startup Script (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Starting OpsDesk Development Services " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$ROOT_DIR = (Resolve-Path "$PSScriptRoot/..").Path
$BACKEND_DIR = "$ROOT_DIR/backend"
$FRONTEND_DIR = "$ROOT_DIR/frontend"

# Check Python environment
$PYTHON = "$BACKEND_DIR/.venv/Scripts/python.exe"
if (-not (Test-Path $PYTHON)) {
    Write-Host "[OpsDesk] Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv "$BACKEND_DIR/.venv"
    & "$BACKEND_DIR/.venv/Scripts/python.exe" -m pip install -r "$BACKEND_DIR/requirements.txt"
}

# Start backend in a background process
Write-Host "[OpsDesk] Starting Backend FastAPI server on http://127.0.0.1:8000..." -ForegroundColor Green
$backendProcess = Start-Process -FilePath $PYTHON -ArgumentList "-m uvicorn opsdesk.backend.app.main:app --host 127.0.0.1 --port 8000 --reload" -WorkingDirectory (Resolve-Path "$ROOT_DIR/..").Path -PassThru

# Start frontend in current window or background
Write-Host "[OpsDesk] Starting Frontend Vite dev server on http://localhost:5173..." -ForegroundColor Green
Set-Location $FRONTEND_DIR
npm run dev

# Cleanup if frontend exits
Stop-Process -Id $backendProcess.Id -Force -ErrorAction SilentlyContinue
