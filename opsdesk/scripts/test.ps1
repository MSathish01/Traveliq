# OpsDesk Test Runner Script (Windows PowerShell)
$ErrorActionPreference = "Stop"

$ROOT_DIR = (Resolve-Path "$PSScriptRoot/..").Path
$WORKSPACE_ROOT = (Resolve-Path "$ROOT_DIR/..").Path
$BACKEND_DIR = "$ROOT_DIR/backend"
$FRONTEND_DIR = "$ROOT_DIR/frontend"
$PYTHON = "$BACKEND_DIR/.venv/Scripts/python.exe"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "       Running OpsDesk Test Suites        " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

$testsFailed = $false

# 1. Backend tests
Write-Host "`n>>> [1/2] Running Backend Tests (pytest)..." -ForegroundColor Green
$env:PYTHONPATH = $WORKSPACE_ROOT
& $PYTHON -m pytest "$ROOT_DIR/backend/tests" -v
if ($LASTEXITCODE -ne 0) {
    Write-Host "[Error] Backend tests failed!" -ForegroundColor Red
    $testsFailed = $true
}

# 2. Frontend tests
Write-Host "`n>>> [2/2] Running Frontend Tests (vitest)..." -ForegroundColor Green
Set-Location $FRONTEND_DIR
npm run test
if ($LASTEXITCODE -ne 0) {
    Write-Host "[Error] Frontend tests failed!" -ForegroundColor Red
    $testsFailed = $true
}

if ($testsFailed) {
    Write-Host "`n==========================================" -ForegroundColor Cyan
    Write-Host "       Some Tests FAILED!                  " -ForegroundColor Red
    Write-Host "==========================================" -ForegroundColor Cyan
    exit 1
} else {
    Write-Host "`n==========================================" -ForegroundColor Cyan
    Write-Host "       All OpsDesk Tests Passed!          " -ForegroundColor Green
    Write-Host "==========================================" -ForegroundColor Cyan
}
