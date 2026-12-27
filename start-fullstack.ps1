$ErrorActionPreference = "Stop"

$RootDir = $PSScriptRoot
$PythonExe = Join-Path $RootDir ".venv\Scripts\python.exe"
$BackendDir = Join-Path $RootDir "backend"
$SeedScript = Join-Path $BackendDir "seed_demo.py"
$AppScript = Join-Path $BackendDir "app.py"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Virtualenv Python not found at $PythonExe"
    exit 1
}

Write-Host "[VidyaSetu] Initializing SQLite database and seeding demo data..." -ForegroundColor Cyan
& $PythonExe $SeedScript
if ($LASTEXITCODE -ne 0) {
    Write-Error "Database seed failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}

Write-Host "[VidyaSetu] Starting Flask backend on http://127.0.0.1:5000 ..." -ForegroundColor Green
$BackendProc = Start-Process -FilePath $PythonExe `
    -ArgumentList $AppScript `
    -WorkingDirectory $BackendDir `
    -NoNewWindow `
    -PassThru

Write-Host "[VidyaSetu] Starting Vite frontend on http://localhost:5176 ..." -ForegroundColor Green
$FrontendProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev", "--", "--port", "5176" `
    -WorkingDirectory $RootDir `
    -NoNewWindow `
    -PassThru

Write-Host ""
Write-Host "VidyaSetu Full-Stack is running:" -ForegroundColor Yellow
Write-Host "  Frontend: http://localhost:5176"
Write-Host "  Backend:  http://127.0.0.1:5000/api/health"
Write-Host "  Demo login: ananya / vidyasetu123"
Write-Host "Press Ctrl+C to stop both servers." -ForegroundColor Yellow

try {
    while (-not $BackendProc.HasExited -and -not $FrontendProc.HasExited) {
        Start-Sleep -Milliseconds 500
    }
}
finally {
    Write-Host "`n[VidyaSetu] Shutting down servers..." -ForegroundColor Cyan
    if ($BackendProc -and -not $BackendProc.HasExited) {
        Stop-Process -Id $BackendProc.Id -Force -ErrorAction SilentlyContinue
    }
    if ($FrontendProc -and -not $FrontendProc.HasExited) {
        Stop-Process -Id $FrontendProc.Id -Force -ErrorAction SilentlyContinue
    }
}
