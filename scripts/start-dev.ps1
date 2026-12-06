# Start FastAPI backend and Next.js frontend for local development
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$UserNode = Join-Path $env:USERPROFILE ".local\nodejs"
if (Test-Path $UserNode) {
    $env:PATH = "$UserNode;$env:PATH"
}

Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$backendProc = Start-Process -FilePath (Join-Path $RootDir "backend\.venv\Scripts\uvicorn.exe") `
    -ArgumentList "app.main:app", "--app-dir", (Join-Path $RootDir "backend"), "--host", "127.0.0.1", "--port", "8000", "--reload" `
    -PassThru

try {
    Write-Host "Starting Next.js frontend on http://localhost:3000 ..." -ForegroundColor Cyan
    Push-Location (Join-Path $RootDir "frontend")
    npm run dev
}
finally {
    Pop-Location -ErrorAction SilentlyContinue
    if ($backendProc -and !$backendProc.HasExited) {
        Stop-Process -Id $backendProc.Id -Force
    }
}
