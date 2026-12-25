$ErrorActionPreference = "Stop"

$root = Split-Path $PSScriptRoot -Parent

$python = Join-Path $root ".venv\Scripts\python.exe"
$frontend = Join-Path $root "frontend"

if (!(Test-Path $python)) {
    throw "Python virtual environment not found."
}

foreach ($port in @(8000, 5173)) {
    $listener = Get-NetTCPConnection `
        -LocalPort $port `
        -State Listen `
        -ErrorAction SilentlyContinue

    if ($listener) {
        throw "Port $port is already in use. Stop the existing server first."
    }
}

$apiCommand = "Set-Location '$root'; & '$python' -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"

$frontendCommand = "Set-Location '$frontend'; npm.cmd run dev"

Start-Process powershell.exe -ArgumentList @(
    "-NoExit",
    "-Command",
    $apiCommand
)

$ready = $false

for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1

    try {
        $health = Invoke-RestMethod `
            -Uri "http://127.0.0.1:8000/api/v1/health" `
            -TimeoutSec 2

        if ($health.status -eq "ok") {
            $ready = $true
            break
        }
    }
    catch {
        # Wait for API startup.
    }
}

if (!$ready) {
    throw "FastAPI did not become ready. Check its PowerShell window."
}

Start-Process powershell.exe -ArgumentList @(
    "-NoExit",
    "-Command",
    $frontendCommand
)

$frontendReady = $false

for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1

    try {
        $response = Invoke-WebRequest `
            -Uri "http://127.0.0.1:5173" `
            -UseBasicParsing `
            -TimeoutSec 2

        if ($response.StatusCode -eq 200) {
            $frontendReady = $true
            break
        }
    }
    catch {
        # Wait for frontend startup.
    }
}

if (!$frontendReady) {
    throw "Frontend did not become ready. Check its PowerShell window."
}

Start-Process "http://127.0.0.1:5173"

Write-Host "SUCCESS: NexusData v2 development servers ready" -ForegroundColor Green
