# Genie 3D - build and desktop launcher
[CmdletBinding()]
param(
    [switch]$Dev,
    [switch]$Build,
    [switch]$Kill
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

Write-Host ""
Write-Host "  ======================================" -ForegroundColor Cyan
Write-Host "           Genie 3D Desktop App         " -ForegroundColor Cyan
Write-Host "  ======================================" -ForegroundColor Cyan
Write-Host ""

$exePath = Join-Path $root "genie3d-app\src-tauri\target\release\app.exe"

# ── Helper: Force-kill any processes on port 8765, any app/genie3d instances, and orphaned python backends ────
function Stop-AllGenieProcesses {
    param([string]$Reason = "Cleaning up")
    Write-Host "[Launcher] $Reason..." -ForegroundColor Yellow

    # 1. Terminate any processes holding port 8765
    try {
        $conns = Get-NetTCPConnection -LocalPort 8765 -ErrorAction SilentlyContinue
        foreach ($c in $conns) {
            if ($c.OwningProcess -gt 0) {
                Write-Host "[Launcher] Stopping backend process on port 8765 (PID $($c.OwningProcess))..." -ForegroundColor Cyan
                Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue
            }
        }
    }
    catch {}

    # 2. Terminate any app.exe or genie3d.exe instances
    Get-Process -Name "app", "genie3d", "genie3d-app" -ErrorAction SilentlyContinue | ForEach-Object {
        Write-Host "[Launcher] Stopping $($_.ProcessName).exe instance (PID $($_.Id))..." -ForegroundColor Cyan
        Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
    }

    # 3. Terminate any orphaned python processes running genie3d_api
    try {
        Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" -ErrorAction SilentlyContinue | Where-Object {
            $_.CommandLine -match "genie3d_api"
        } | ForEach-Object {
            Write-Host "[Launcher] Stopping orphaned Python backend (PID $($_.ProcessId))..." -ForegroundColor Cyan
            Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
        }
    }
    catch {}

    # 4. Kill zombie powershell.exe instances (>1 hour old, not current process)
    #    These accumulate from VS Code PSES and cause ETIMEDOUT on named pipes
    try {
        $cutoff = (Get-Date).AddHours(-1)
        Get-Process -Name 'powershell','pwsh' -ErrorAction SilentlyContinue | Where-Object {
            $_.Id -ne $PID -and $_.StartTime -lt $cutoff
        } | ForEach-Object {
            Write-Host "[Launcher] Killing zombie $($_.ProcessName).exe (PID $($_.Id), started $($_.StartTime))..." -ForegroundColor DarkYellow
            Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
        }
    }
    catch {}
}

# If user passed -Kill switch, perform cleanup and exit immediately
if ($Kill) {
    Stop-AllGenieProcesses -Reason "Manual process shutdown requested (-Kill)"
    Write-Host "[Launcher] All Genie 3D processes stopped." -ForegroundColor Green
    exit 0
}

# Launch the installed build immediately. Rebuild explicitly with -Build.
$needsBuild = $Build -or (-not (Test-Path $exePath) -and -not $Dev)

if ($needsBuild) {
    Write-Host "[Launcher] Building optimized production binary..." -ForegroundColor Cyan
    Push-Location (Join-Path $root "genie3d-app")
    try {
        npx tauri build --no-bundle
        if ($LASTEXITCODE -ne 0) {
            Write-Error "Build failed."
            exit $LASTEXITCODE
        }
    }
    finally {
        Pop-Location
    }
}

if ($Dev) {
    Stop-AllGenieProcesses -Reason "Ensuring clean dev environment"
    Write-Host "[Launcher] Starting in Development Mode (HMR + Tauri-managed backend)..." -ForegroundColor Yellow
    Write-Host "[Launcher] Set GENIE_EXTERNAL_BACKEND=1 before launch to use your own uvicorn --reload process." -ForegroundColor DarkGray
    Push-Location (Join-Path $root "genie3d-app")
    try {
        npx tauri dev
    }
    finally {
        Pop-Location
        Write-Host '[Launcher] App closed.' -ForegroundColor Green
    }
    exit 0
}

# ── Fast Production Launch ──────────────────────────────────────────
Write-Host "[Launcher] Launching Genie 3D; the app now owns and supervises its Python backend." -ForegroundColor Green
$appProc = Start-Process -FilePath $exePath -WorkingDirectory $root -PassThru
Write-Host "[Launcher] Desktop started (PID $($appProc.Id))." -ForegroundColor Green
