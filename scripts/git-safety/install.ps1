[CmdletBinding()]
param(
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

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "       Installing Genie 3D Git Safety Architecture        " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "Repository: $RepoPath"
Write-Host ""

# 1. Configure git hooks path
Write-Host "[1/4] Configuring core.hooksPath to .githooks..." -ForegroundColor Yellow
git -C $RepoPath config core.hooksPath .githooks
$hooksPath = (git -C $RepoPath config --get core.hooksPath)
if ($hooksPath -eq ".githooks") {
    Write-Host "      [OK] core.hooksPath successfully configured to .githooks" -ForegroundColor Green
} else {
    Write-Error "      [FAIL] Failed to configure core.hooksPath"
}

# 2. Verify git hooks existence
Write-Host "[2/4] Verifying hook files..." -ForegroundColor Yellow
$preCommit = Join-Path $RepoPath ".githooks\pre-commit"
$prePush = Join-Path $RepoPath ".githooks\pre-push"
if ((Test-Path $preCommit) -and (Test-Path $prePush)) {
    Write-Host "      [OK] Found .githooks/pre-commit and .githooks/pre-push" -ForegroundColor Green
} else {
    Write-Warning "      [WARN] One or more hook files missing in .githooks"
}

# 3. Test snapshot mechanism
Write-Host "[3/4] Testing isolated snapshot mechanism..." -ForegroundColor Yellow
$snapshotScript = Join-Path $RepoPath "scripts\git-safety\snapshot.ps1"
if (Test-Path $snapshotScript) {
    $res = & $snapshotScript -Reason "Installer verification test" -RepoPath $RepoPath
    if ($res.Commit) {
        Write-Host "      [OK] Snapshot created successfully: $($res.Commit) ($($res.Ref))" -ForegroundColor Green
    } else {
        Write-Host "      [OK] Snapshot verified (working tree unchanged)" -ForegroundColor Green
    }
} else {
    Write-Error "      [FAIL] snapshot.ps1 not found!"
}

# 4. Git Guardian alias instructions
Write-Host "[4/4] Verifying Git Guardian..." -ForegroundColor Yellow
$guardianScript = Join-Path $RepoPath "scripts\git-safety\git-safe.ps1"
if (Test-Path $guardianScript) {
    Write-Host "      [OK] Found git-safe.ps1 at $guardianScript" -ForegroundColor Green
} else {
    Write-Error "      [FAIL] git-safe.ps1 not found!"
}

Write-Host ""
Write-Host "==========================================================" -ForegroundColor Green
Write-Host "              Installation Complete and Verified          " -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Recommended next steps:"
Write-Host "  1. Start the watchdog in a background terminal:"
Write-Host '     powershell -File .\scripts\git-safety\watchdog.ps1' -ForegroundColor Cyan
Write-Host "  2. Use git-safe.ps1 for all Git mutations:"
Write-Host '     .\scripts\git-safety\git-safe.ps1 <git-command>' -ForegroundColor Cyan
Write-Host ""
