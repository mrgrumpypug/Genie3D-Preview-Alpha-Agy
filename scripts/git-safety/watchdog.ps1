[CmdletBinding()]
param(
    [Parameter(Mandatory=$false)]
    [int]$QuietSeconds = 30,

    [Parameter(Mandatory=$false)]
    [string]$RepoPath = ""
)

$ErrorActionPreference = "Continue"

if (-not $RepoPath) {
    $RepoPath = (git rev-parse --show-toplevel 2>$null)
    if (-not $RepoPath) {
        $RepoPath = (Get-Location).Path
    }
}

$RepoPath = (Resolve-Path $RepoPath).Path
$snapshotScript = Join-Path $RepoPath "scripts\git-safety\snapshot.ps1"

if (-not (Test-Path $snapshotScript)) {
    Write-Error "Cannot find snapshot script: $snapshotScript"
    exit 1
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "         Genie 3D Independent Git Safety Watchdog        " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "Watching:       $RepoPath"
Write-Host "Quiet interval: $QuietSeconds seconds"
Write-Host "Press Ctrl+C to stop watchdog."
Write-Host ""

# State variables
$global:lastWriteTime = [DateTime]::MinValue
$global:pendingSnapshot = $false

$fsw = New-Object System.IO.FileSystemWatcher
$fsw.Path = $RepoPath
$fsw.IncludeSubdirectories = $true
$fsw.EnableRaisingEvents = $true
$fsw.NotifyFilter = [System.IO.NotifyFilters]'FileName, LastWrite, DirectoryName'

$filterRegex = '[\\/](\.git|node_modules|venv|\.venv|models|datasets|output|logs|dist|target|__pycache__)[\\/]'

$onChange = {
    param($sender, $eventArgs)
    $path = $eventArgs.FullPath
    if ($path -match $filterRegex) {
        return
    }
    # Only track relevant files
    if ($path -match '\.(ts|tsx|js|jsx|json|html|css|rs|toml|py|md|yaml|yml|sh|bat|ps1|txt)$') {
        $global:lastWriteTime = [DateTime]::Now
        $global:pendingSnapshot = $true
    }
}

$handlers = @(
    Register-ObjectEvent -InputObject $fsw -EventName 'Changed' -Action $onChange,
    Register-ObjectEvent -InputObject $fsw -EventName 'Created' -Action $onChange,
    Register-ObjectEvent -InputObject $fsw -EventName 'Deleted' -Action $onChange,
    Register-ObjectEvent -InputObject $fsw -EventName 'Renamed' -Action $onChange
)

try {
    while ($true) {
        Start-Sleep -Seconds 2

        if ($global:pendingSnapshot) {
            $elapsed = ([DateTime]::Now - $global:lastWriteTime).TotalSeconds
            if ($elapsed -ge $QuietSeconds) {
                $global:pendingSnapshot = $false
                Write-Host "[Watchdog $(Get-Date -Format 'HH:mm:ss')] Filesystem quiet threshold reached ($QuietSeconds s). Generating autosave snapshot..." -ForegroundColor Yellow
                & $snapshotScript -Reason "filesystem quiet checkpoint" -RepoPath $RepoPath
            }
        }
    }
}
finally {
    $fsw.EnableRaisingEvents = $false
    $handlers | ForEach-Object { Unregister-Event -SourceIdentifier $_.Name -ErrorAction SilentlyContinue }
    $fsw.Dispose()
    Write-Host "[Watchdog] Stopped." -ForegroundColor Gray
}
