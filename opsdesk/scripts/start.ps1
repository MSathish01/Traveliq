# OpsDesk One-Command Local Startup Script (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Starting OpsDesk Development Services " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$ROOT_DIR = (Resolve-Path "$PSScriptRoot/..").Path
$WORKSPACE_ROOT = (Resolve-Path "$ROOT_DIR/..").Path
$BACKEND_DIR = "$ROOT_DIR/backend"
$FRONTEND_DIR = "$ROOT_DIR/frontend"

$PYTHON = "$BACKEND_DIR/.venv/Scripts/python.exe"
if (-not (Test-Path $PYTHON)) {
    Write-Host "[OpsDesk] Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv "$BACKEND_DIR/.venv"
}

$dependencyCheck = & $PYTHON -c "import importlib.util, sys; sys.exit(any(importlib.util.find_spec(name) is None for name in ('alembic', 'bcrypt', 'fastapi', 'sqlalchemy', 'uvicorn')))" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[OpsDesk] Installing backend dependencies..." -ForegroundColor Yellow
    & $PYTHON -m pip install -r "$BACKEND_DIR/requirements.txt"
    if ($LASTEXITCODE -ne 0) { throw "Backend dependency installation failed." }
}

if (-not (Test-Path "$FRONTEND_DIR/node_modules/.bin/vite.cmd")) {
    Write-Host "[OpsDesk] Installing frontend dependencies..." -ForegroundColor Yellow
    npm --prefix $FRONTEND_DIR install
    if ($LASTEXITCODE -ne 0) { throw "Frontend dependency installation failed." }
}

Set-Location $WORKSPACE_ROOT
$env:PYTHONPATH = $WORKSPACE_ROOT
Write-Host "[OpsDesk] Applying database migrations..." -ForegroundColor Yellow
& $PYTHON -m alembic -c "$BACKEND_DIR/alembic.ini" upgrade head
if ($LASTEXITCODE -ne 0) { throw "Database migration failed." }

if ($env:OPSDESK_DEMO_PASSWORD) {
    Write-Host "[OpsDesk] Loading synthetic demo data..." -ForegroundColor Yellow
    & $PYTHON "$ROOT_DIR/seed/generate_seed.py"
    if ($LASTEXITCODE -ne 0) { throw "Seed data generation failed." }
} else {
    Write-Host "[OpsDesk] Demo accounts were not seeded. Set OPSDESK_DEMO_PASSWORD and run 'npm run seed'." -ForegroundColor Yellow
}

# Start backend in a background process
Write-Host "[OpsDesk] Starting Backend FastAPI server on http://127.0.0.1:8000..." -ForegroundColor Green
$backendProcess = Start-Process -FilePath $PYTHON -ArgumentList "-m uvicorn opsdesk.backend.app.main:app --host 127.0.0.1 --port 8000 --reload" -WorkingDirectory $WORKSPACE_ROOT -PassThru

# Start frontend in current window or background
Write-Host "[OpsDesk] Starting Frontend Vite dev server on http://localhost:5173..." -ForegroundColor Green
Set-Location $FRONTEND_DIR
npm run dev

# Cleanup if frontend exits
Stop-Process -Id $backendProcess.Id -Force -ErrorAction SilentlyContinue
