[CmdletBinding()]
param(
    [Parameter(Mandatory=$false)]
    [string]$Reason = "manual snapshot",

    [Parameter(Mandatory=$false)]
    [string]$TargetRef = "",

    [Parameter(Mandatory=$false)]
    [string]$RepoPath = ""
)

# Avoid PowerShell treating native tool stderr (like CRLF warnings) as fatal errors
$ErrorActionPreference = "Continue"

if (-not $RepoPath) {
    $RepoPath = (git rev-parse --show-toplevel 2>$null)
    if (-not $RepoPath) {
        $RepoPath = (Get-Location).Path
    }
}

$RepoPath = (Resolve-Path $RepoPath).Path

# Verify git repo
$gitDir = git -C $RepoPath rev-parse --git-dir 2>$null
if (-not $gitDir) {
    Write-Error "Not a git repository: $RepoPath"
    exit 1
}

# Current branch or detached commit
$currentBranch = (git -C $RepoPath branch --show-current 2>$null)
if (-not $currentBranch) {
    $currentBranch = "detached-" + (git -C $RepoPath rev-parse --short HEAD 2>$null)
}
$branchSlug = $currentBranch -replace '[^a-zA-Z0-9_\-]', '_'

if (-not $TargetRef) {
    $TargetRef = "refs/autosave/$branchSlug"
}

# Fast porcelain check (standard mode, ~60ms)
$statusLines = (git -C $RepoPath status --porcelain 2>$null)
$safeUntracked = @()

foreach ($line in ($statusLines -split "`n")) {
    $trimmed = $line.Trim()
    if ($trimmed.StartsWith("??")) {
        $relPath = $trimmed.Substring(3).Trim().Trim('"')
        # Skip known heavy / non-source directories
        if ($relPath -match '^(models|datasets|data|output|ldraw|omr|logs|venv|\.venv|dist|target|Hunyuan3D|TRELLIS|TripoSR)[\\/]?$') {
            continue
        }
        $fullPath = Join-Path $RepoPath $relPath
        if (Test-Path $fullPath -PathType Leaf) {
            $len = (Get-Item $fullPath).Length
            if ($len -le 20MB -and $relPath -match '\.(ts|tsx|js|mjs|cjs|jsx|json|html|css|rs|toml|py|md|yaml|yml|sh|bat|ps1|txt)$') {
                $safeUntracked += $relPath
            }
        } elseif (Test-Path $fullPath -PathType Container) {
            if ($relPath -match '^(genie3d-app|genie3d_api|scripts|tests|docs|\.githooks)') {
                $safeUntracked += $relPath
            }
        }
    }
}

# Setup private temporary index
$tempIndex = [System.IO.Path]::GetTempFileName()
$previousIndexEnv = $env:GIT_INDEX_FILE

try {
    $env:GIT_INDEX_FILE = $tempIndex

    # Read current HEAD into private temporary index
    & git.exe -C $RepoPath read-tree HEAD 2>$null

    # Add all tracked modifications into private index
    & git.exe -C $RepoPath -c core.autocrlf=false add -u . 2>$null

    # Add safe untracked files/folders
    foreach ($item in $safeUntracked) {
        & git.exe -C $RepoPath -c core.autocrlf=false add -- $item 2>$null
    }

    # Write tree object
    $treeSha = (& git.exe -C $RepoPath write-tree 2>$null)
    if (-not $treeSha -or $treeSha.Length -ne 40) {
        Write-Error "Failed to write Git tree object."
        exit 1
    }

    # Check if tree changed since last snapshot
    $lastSnapshotCommit = (& git.exe -C $RepoPath rev-parse --verify "$TargetRef^{commit}" 2>$null)
    if ($lastSnapshotCommit) {
        $lastTree = (& git.exe -C $RepoPath rev-parse "$lastSnapshotCommit^{tree}" 2>$null)
        if ($lastTree -eq $treeSha) {
            Write-Host "[Git-Safety] No changes since last snapshot ($lastSnapshotCommit)."
            return [PSCustomObject]@{
                Status = "unchanged"
                Tree = $treeSha
                Commit = $lastSnapshotCommit
                Ref = $TargetRef
            }
        }
    }

    # Prepare parent commit
    $parentArgs = @()
    if ($lastSnapshotCommit) {
        $parentArgs += "-p", $lastSnapshotCommit
    } else {
        $headCommit = (& git.exe -C $RepoPath rev-parse --verify "HEAD^{commit}" 2>$null)
        if ($headCommit) {
            $parentArgs += "-p", $headCommit
        }
    }

    $timestamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss zzz")
    $commitMsg = @"
Genie3D Autosnapshot: $Reason

Timestamp: $timestamp
Branch:    $currentBranch
Reason:    $Reason
Tree:      $treeSha
"@

    $snapshotCommit = ($commitMsg | & git.exe -C $RepoPath -c user.name="Genie3D Watchdog" -c user.email="watchdog@local" commit-tree $treeSha @parentArgs 2>$null)
    if (-not $snapshotCommit -or $snapshotCommit.Length -ne 40) {
        Write-Error "Failed to create snapshot commit."
        exit 1
    }

    # Update ref
    & git.exe -C $RepoPath update-ref $TargetRef $snapshotCommit 2>$null

    # Append to log
    $logDir = Join-Path $RepoPath "logs"
    if (-not (Test-Path $logDir)) {
        New-Item -ItemType Directory -Path $logDir -Force | Out-Null
    }
    $logFile = Join-Path $logDir "git-safety-snapshots.log"
    $logEntry = "$timestamp | Branch: $currentBranch | Ref: $TargetRef | Commit: $snapshotCommit | Reason: $Reason"
    Add-Content -Path $logFile -Value $logEntry -Encoding utf8

    Write-Host "[Git-Safety] Snapshot created: $snapshotCommit -> $TargetRef ($Reason)"

    return [PSCustomObject]@{
        Status = "created"
        Tree = $treeSha
        Commit = $snapshotCommit
        Ref = $TargetRef
    }
}
finally {
    if ($previousIndexEnv) {
        $env:GIT_INDEX_FILE = $previousIndexEnv
    } else {
        Remove-Item Env:\GIT_INDEX_FILE -ErrorAction SilentlyContinue
    }

    if (Test-Path $tempIndex) {
        Remove-Item -Path $tempIndex -Force -ErrorAction SilentlyContinue
    }
}
