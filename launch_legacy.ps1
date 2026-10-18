# Genie 3D - One-Click Dev Launcher
# Run from the project root: .\launch.ps1
# Requires: Python venv at .\venv, Node 18+

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

Write-Host ""
Write-Host "  ╔══════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "  ║         Genie 3D Launcher        ║" -ForegroundColor Cyan
Write-Host "  ╚══════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# ── 0. Port Lifecycle Management ──────────────────────────────────
function Kill-PortProcess {
    param([int]$Port)
    try {
        $conns = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
        foreach ($conn in $conns) {
            if ($conn.OwningProcess -and $conn.OwningProcess -gt 0) {
                Write-Host "[Shutdown] Killing process $($conn.OwningProcess) on port $Port..." -ForegroundColor Yellow
                Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
            }
        }
    } catch {}
}

function Wait-ForPortRelease {
    param([int]$Port)
    $maxWait = 10
    $waited = 0
    while ($waited -lt $maxWait) {
        $conns = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
        if (-not $conns) { return }
        Start-Sleep -Seconds 1
        $waited++
    }
    if ($waited -eq $maxWait) {
        Write-Host "[Warning] Port $Port might still be locked!" -ForegroundColor Red
    }
}

Write-Host "[Setup] Cleaning up old processes..." -ForegroundColor Yellow
Kill-PortProcess -Port 8765
Kill-PortProcess -Port 1420
Wait-ForPortRelease -Port 8765
Wait-ForPortRelease -Port 1420

# ── 1. Check Python venv ─────────────────────────────────────────
$python = Join-Path $root "venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Host "[Setup] Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# ── 2. Install / verify API dependencies ────────────────────────
Write-Host "[Setup] Verifying Python dependencies..." -ForegroundColor Yellow
& $python -m pip install -q -r (Join-Path $root "genie3d_api\requirements.txt")
Write-Host "[OK] Python dependencies ready." -ForegroundColor Green

# ── 3. Create output directory ───────────────────────────────────
$outputDir = Join-Path $root "output"
if (-not (Test-Path $outputDir)) { New-Item -ItemType Directory -Path $outputDir | Out-Null }

$apiProcess = $null
$uiProcess = $null

try {
    # ── 4. Start FastAPI backend ─────────────────────────────────────
    Write-Host "[API] Starting Genie 3D API on http://127.0.0.1:8765 ..." -ForegroundColor Cyan
    $apiProcess = Start-Process -FilePath $python -ArgumentList "-m", "uvicorn", "genie3d_api.server:app", "--host", "127.0.0.1", "--port", "8765", "--log-level", "info" `
        -WorkingDirectory $root -PassThru -NoNewWindow

    Write-Host "[API] PID $($apiProcess.Id) - waiting for startup..." -ForegroundColor Cyan
    Start-Sleep -Seconds 3

    # Verify it's up
    try {
        $health = Invoke-RestMethod "http://127.0.0.1:8765/health" -TimeoutSec 5
        Write-Host "[API] $($health.status) - $($health.app)" -ForegroundColor Green
    }
    catch {
        Write-Host '[API] Warning: health check failed (model loading may still be in progress)' -ForegroundColor Yellow
    }

    # ── 5. Start React dev server ────────────────────────────────────
    Write-Host "[UI] Starting React dev server on port 1420..." -ForegroundColor Cyan
    Set-Location (Join-Path $root "genie3d-app")
    
    # We use Start-Process to capture PID. Ensure we launch cmd.exe on Windows.
    $uiProcess = Start-Process -FilePath "cmd.exe" -ArgumentList "/c npm run dev -- --port 1420 --strictPort" -PassThru -NoNewWindow

    Write-Host "[UI] PID $($uiProcess.Id) - Press Ctrl+C to stop both servers." -ForegroundColor Cyan
    
    # Loop indefinitely until script is interrupted (Ctrl+C)
    while ($true) {
        Start-Sleep -Seconds 1
    }
}
finally {
    # Clean up processes on exit
    Write-Host "`n[Shutdown] Stopping servers..." -ForegroundColor Yellow
    if ($apiProcess -and (-not $apiProcess.HasExited)) {
        Stop-Process -Id $apiProcess.Id -Force -ErrorAction SilentlyContinue
    }
    if ($uiProcess -and (-not $uiProcess.HasExited)) {
        Stop-Process -Id $uiProcess.Id -Force -ErrorAction SilentlyContinue
    }
    
    # Failsafe: Child processes (like node.exe) might outlive the npm.cmd shell.
    # Kill whatever is holding the ports.
    foreach ($port in @(8765, 1420)) {
        Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue | ForEach-Object {
            if ($_.OwningProcess -and $_.OwningProcess -gt 0) {
                Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue
            }
        }
    }
    Write-Host "[Shutdown] Done." -ForegroundColor Green
}
