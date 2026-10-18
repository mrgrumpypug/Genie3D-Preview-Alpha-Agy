# download_models.ps1 — Genie 3D Model Downloader & Verification CLI
[CmdletBinding()]
param(
    [string]$Model = "",
    [switch]$VerifyOnly,
    [switch]$List
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot | Split-Path -Parent
$python = Join-Path $root "venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    Write-Host "[!] venv python not found at $python. Falling back to system python..." -ForegroundColor Yellow
    $python = "python"
}

$argsList = @((Join-Path $root "scripts/download_models.py"))

if ($List -or ($Model -eq "" -and -not $VerifyOnly)) {
    $argsList += "--list"
} elseif ($VerifyOnly) {
    $argsList += "--verify-only"
} elseif ($Model -eq "all") {
    $argsList += "--all"
} else {
    $argsList += "--model"
    $argsList += $Model
}

& $python $argsList
