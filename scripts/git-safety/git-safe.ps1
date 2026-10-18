[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$GitArgs
)

$ErrorActionPreference = "Continue"

if (-not $GitArgs -or $GitArgs.Count -eq 0) {
    & git.exe
    exit $LASTEXITCODE
}

$RepoPath = (git rev-parse --show-toplevel 2>$null)
if (-not $RepoPath) {
    # Not inside a git repository, pass through directly
    & git.exe @GitArgs
    exit $LASTEXITCODE
}

$cmdString = $GitArgs -join " "

# Check for dangerous operation patterns
$isDangerous = $false
$dangerReason = ""

if ($cmdString -match 'reset\s+.*--hard' -or $cmdString -match 'reset\s+--merge') {
    $isDangerous = $true
    $dangerReason = "Hard reset will discard all uncommitted changes and move HEAD."
}
elseif ($cmdString -match 'clean\s+.*-f') {
    $isDangerous = $true
    $dangerReason = "Git clean will permanently delete untracked files and directories."
}
elseif ($cmdString -match '\brestore\b') {
    # Restoring working-tree files discards uncommitted edits
    if ($cmdString -notmatch '--staged' -or $cmdString -match '--worktree') {
        $isDangerous = $true
        $dangerReason = "Git restore will overwrite working tree modifications with index/commit versions."
    }
}
elseif ($cmdString -match 'checkout\s+.*(--|-f|--force)') {
    $isDangerous = $true
    $dangerReason = "Forced checkout will overwrite working tree files."
}
elseif ($cmdString -match 'switch\s+.*--discard-changes') {
    $isDangerous = $true
    $dangerReason = "Switching with discard-changes will discard all uncommitted modifications."
}
elseif ($cmdString -match 'branch\s+.*(-D|-d)') {
    $isDangerous = $true
    $dangerReason = "Deleting a branch can orphan unmerged commits."
}
elseif ($cmdString -match 'tag\s+.*-d') {
    $isDangerous = $true
    $dangerReason = "Deleting a tag can orphan pinned historical objects."
}
elseif ($cmdString -match 'stash\s+(drop|clear)') {
    $isDangerous = $true
    $dangerReason = "Dropping or clearing stash permanently discards saved working-tree state."
}
elseif ($cmdString -match 'worktree\s+(remove|prune)') {
    $isDangerous = $true
    $dangerReason = "Removing or pruning a worktree deletes working-tree state."
}
elseif ($cmdString -match '\b(prune|reflog\s+expire|gc\s+--prune)\b') {
    $isDangerous = $true
    $dangerReason = "Pruning or expiring reflogs permanently deletes unreachable objects."
}
elseif ($cmdString -match 'push\s+.*(--force|--force-with-lease|-f\b)') {
    $isDangerous = $true
    $dangerReason = "Force-pushing overwrites remote history."
}
elseif ($cmdString -match 'update-ref\s+.*-d') {
    $isDangerous = $true
    $dangerReason = "Deleting refs can orphan commit chains."
}

if (-not $isDangerous) {
    # Safe command: pass through directly
    & git.exe @GitArgs
    exit $LASTEXITCODE
}

# ── DANGEROUS OPERATION DETECTED ──
Write-Host ""
Write-Host "================================================================" -ForegroundColor Red
Write-Host "         [GIT GUARDIAN] DANGEROUS OPERATION INTERCEPTED        " -ForegroundColor Red
Write-Host "================================================================" -ForegroundColor Red
Write-Host "Requested command : git $cmdString" -ForegroundColor Yellow
Write-Host "Risk              : $dangerReason" -ForegroundColor Yellow
Write-Host ""

# 1. Trigger immediate emergency snapshot
$snapshotScript = Join-Path $RepoPath "scripts\git-safety\snapshot.ps1"
if (Test-Path $snapshotScript) {
    Write-Host "[Guardian] Creating emergency pre-destructive snapshot..." -ForegroundColor Cyan
    $snapResult = & $snapshotScript -Reason "pre-destructive gate: git $cmdString" -RepoPath $RepoPath
    Write-Host "[Guardian] Emergency snapshot: $($snapResult.Commit) ($($snapResult.Ref))" -ForegroundColor Green
} else {
    Write-Warning "[Guardian] snapshot.ps1 not found! Cannot create emergency snapshot."
}

# 2. Inspect uncommitted dirty files
$status = (git -C $RepoPath status --short 2>$null)
$dirtyCount = ($status -split "`n" | Where-Object { $_.Trim() }).Count
Write-Host "Current Branch    : $(git -C $RepoPath branch --show-current)"
Write-Host "Uncommitted files : $dirtyCount"
if ($dirtyCount -gt 0) {
    Write-Host "Modified/untracked files at risk:" -ForegroundColor Yellow
    $status | Select-Object -First 10 | ForEach-Object { Write-Host "  $_" -ForegroundColor Yellow }
    if ($dirtyCount -gt 10) {
        Write-Host "  ... and $($dirtyCount - 10) more files." -ForegroundColor Yellow
    }
}
Write-Host ""

# 3. Demand human authorization
Write-Host "HUMAN AUTHORIZATION REQUIRED." -ForegroundColor Red
Write-Host "Automated agents are FORBIDDEN from executing this command directly." -ForegroundColor Red
Write-Host "To proceed, type 'CONFIRM' and press Enter, or press Ctrl+C to abort:" -NoNewline -ForegroundColor White
$response = Read-Host

if ($response -eq "CONFIRM") {
    Write-Host "[Guardian] Authorization granted by human operator. Executing command..." -ForegroundColor Green
    & git.exe @GitArgs
    exit $LASTEXITCODE
} else {
    Write-Host ""
    Write-Host "[Guardian] OPERATION ABORTED. No files were modified or deleted." -ForegroundColor Green
    Write-Host "Emergency snapshot remains preserved."
    Write-Host ""
    exit 1
}
