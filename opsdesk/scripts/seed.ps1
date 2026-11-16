$ErrorActionPreference = "Stop"

$ROOT_DIR = (Resolve-Path "$PSScriptRoot/..").Path
$WORKSPACE_ROOT = (Resolve-Path "$ROOT_DIR/..").Path
$PYTHON = "$ROOT_DIR/backend/.venv/Scripts/python.exe"

if (-not (Test-Path $PYTHON)) {
    throw "Backend environment is missing. Run 'npm start' once to create it."
}
if (-not $env:OPSDESK_DEMO_PASSWORD) {
    throw "Set OPSDESK_DEMO_PASSWORD (12-72 UTF-8 bytes) before seeding."
}

$env:PYTHONPATH = $WORKSPACE_ROOT
Set-Location $WORKSPACE_ROOT
& $PYTHON "$ROOT_DIR/seed/generate_seed.py"
if ($LASTEXITCODE -ne 0) { throw "Seed data generation failed." }
