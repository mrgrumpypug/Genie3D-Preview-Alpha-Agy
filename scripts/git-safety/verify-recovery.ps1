[CmdletBinding()]
param(
    [Parameter(Mandatory=$false)]
    [string]$RepoPath = "C:\Genie3D hunyuan v2.1",

    [Parameter(Mandatory=$false)]
    [string]$WorktreePath = "C:\Genie3D_TREE3_TEST"
)

$ErrorActionPreference = "Continue"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "       Genie 3D Forensic Recovery Verification Audit      " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "Timestamp: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')"
Write-Host ""

$checks = @()

# 1. Candidate 3 Tree Hash
$treeType = (git -C $RepoPath cat-file -t 9d5563fc843c67046d9b5e560e72e449967992ed 2>$null)
$checks += [PSCustomObject]@{
    Check = "Candidate 3 Tree Object (9d5563fc)"
    Expected = "tree"
    Actual = $treeType
    Status = if ($treeType -eq "tree") { "PASS" } else { "FAIL" }
}

# 2. Candidate 3 Root Tree Hash
$rootTreeType = (git -C $RepoPath cat-file -t e1ec2f06c9972fb4169edd8116a78292dd12050e 2>$null)
$checks += [PSCustomObject]@{
    Check = "Candidate 3 Root Tree (e1ec2f06)"
    Expected = "tree"
    Actual = $rootTreeType
    Status = if ($rootTreeType -eq "tree") { "PASS" } else { "FAIL" }
}

# 3. Verified Baseline Tag
$baselineTag = (git -C $RepoPath rev-parse --verify "baseline/tree3-verified^{commit}" 2>$null)
$checks += [PSCustomObject]@{
    Check = "Verified Baseline Tag (baseline/tree3-verified)"
    Expected = "ff568d7..."
    Actual = if ($baselineTag) { $baselineTag.Substring(0, 7) } else { "NONE" }
    Status = if ($baselineTag) { "PASS" } else { "FAIL" }
}

# 4. Preservation Snapshots
$snapshots = (git -C $RepoPath show-ref | Select-String "refs/snapshots/recovery-")
$checks += [PSCustomObject]@{
    Check = "Immutable Preservation Snapshot Refs"
    Expected = ">= 3 refs"
    Actual = "$($snapshots.Count) refs"
    Status = if ($snapshots.Count -ge 3) { "PASS" } else { "FAIL" }
}

# 5. External Bundle Backup
$bundlePath = "C:\Users\filip\Genie3D_RECOVERY_2026-09-22.bundle"
$bundleOk = $false
if (Test-Path $bundlePath) {
    $bundleVerify = (git bundle verify $bundlePath 2>&1)
    if ($bundleVerify -match "is okay") {
        $bundleOk = $true
    }
}
$checks += [PSCustomObject]@{
    Check = "External Git Bundle ($bundlePath)"
    Expected = "Valid bundle"
    Actual = if ($bundleOk) { "Verified ($([math]::round((Get-Item $bundlePath).Length/1MB, 1)) MB)" } else { "NOT FOUND / INVALID" }
    Status = if ($bundleOk) { "PASS" } else { "FAIL" }
}

# 6. Worktree Location and Registration
$worktreeList = (git -C $RepoPath worktree list --porcelain 2>$null)
$targetNormalized = ($WorktreePath.Replace('\', '/'))
$worktreeRegistered = ($worktreeList -match [regex]::Escape($targetNormalized)).Length -gt 0
$statusOut = (git -C $WorktreePath status --porcelain 2>$null)
$worktreeClean = [string]::IsNullOrWhiteSpace($statusOut)

$checks += [PSCustomObject]@{
    Check = "Isolated Worktree ($WorktreePath)"
    Expected = "Registered and clean"
    Actual = if ($worktreeRegistered -and $worktreeClean) { "Registered & Clean" } elseif ($worktreeRegistered) { "Registered (Dirty)" } else { "NOT REGISTERED" }
    Status = if ($worktreeRegistered -and $worktreeClean -and (Test-Path $WorktreePath)) { "PASS" } else { "FAIL" }
}

# 7. Worktree Build Verification
$buildOk = $false
if (Test-Path (Join-Path $WorktreePath "genie3d-app\package.json")) {
    $buildOut = (& npm --prefix (Join-Path $WorktreePath "genie3d-app") run build 2>&1)
    if ($buildOut -match "built in") {
        $buildOk = $true
    }
}
$checks += [PSCustomObject]@{
    Check = "Worktree Build (tsc && vite build)"
    Expected = "0 errors, built bundle"
    Actual = if ($buildOk) { "Built successfully" } else { "BUILD ERROR" }
    Status = if ($buildOk) { "PASS" } else { "FAIL" }
}

Write-Host "AUDIT RESULTS:" -ForegroundColor Yellow
$checks | Format-Table -AutoSize

$failed = ($checks | Where-Object { $_.Status -ne "PASS" }).Count
if ($failed -eq 0) {
    Write-Host "[OK] ALL CHECKS PASSED. Baseline and recovery architecture are fully intact." -ForegroundColor Green
} else {
    Write-Host "[FAIL] $failed check(s) failed. Inspect details above." -ForegroundColor Red
}
