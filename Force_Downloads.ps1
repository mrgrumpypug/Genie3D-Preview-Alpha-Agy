# Force_Downloads.ps1
# This script runs the scrapers, database seeder, and restarts the backend server.

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Starting Lego Model Data Ingestion & Downloader Pipeline" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 1. Run the Python scrapers with the -u unbuffered flag
Write-Host "`n[*] Running Eurobricks ingestion scraper..." -ForegroundColor Yellow
python -u scripts/ingest_eurobricks.py

Write-Host "`n[*] Running OMR downloader..." -ForegroundColor Yellow
python -u scripts/safe_omr_downloader.py

# 2. Run the database seeder
Write-Host "`n[*] Seeding database with mass OMR ingestion..." -ForegroundColor Yellow
python -u scripts/mass_omr_ingestion.py

# 3. Automatically kill any existing Python process running run_backend.py on port 8000 and restart it
Write-Host "`n[*] Checking for existing processes on port 8000..." -ForegroundColor Yellow
$connections = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
$killedAny = $false

if ($connections) {
    foreach ($conn in $connections) {
        $owningPid = $conn.OwningProcess
        if ($owningPid -gt 0) {
            Write-Host "    [!] Found process ID $owningPid running on port 8000. Killing..." -ForegroundColor DarkYellow
            Stop-Process -Id $owningPid -Force -ErrorAction SilentlyContinue
            $killedAny = $true
        }
    }
}

Write-Host "[*] Checking for any python.exe process running run_backend.py..." -ForegroundColor Yellow
$proc = Get-CimInstance Win32_Process -Filter "Name = 'python.exe' and CommandLine like '%run_backend.py%'" -ErrorAction SilentlyContinue
if ($proc) {
    foreach ($p in $proc) {
        Write-Host "    [!] Found process ID $($p.ProcessId) running run_backend.py. Killing..." -ForegroundColor DarkYellow
        Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
        $killedAny = $true
    }
}

if ($killedAny) {
    Write-Host "[+] Old backend process terminated. Waiting 2 seconds for port 8000 to clear..." -ForegroundColor Green
    Start-Sleep -Seconds 2
} else {
    Write-Host "[*] No active backend server detected on port 8000." -ForegroundColor Gray
}

Write-Host "`n[*] Restarting the Backend API server..." -ForegroundColor Yellow
# Run run_backend.py in the background as a separate process
Start-Process -FilePath "python" -ArgumentList "run_backend.py" -NoNewWindow

Write-Host "`n[SUCCESS] Force_Downloads script completed! Backend restarted." -ForegroundColor Green
