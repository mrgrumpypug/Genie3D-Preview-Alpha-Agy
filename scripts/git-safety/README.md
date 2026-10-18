# Genie 3D Git Safety Scripts

This directory contains the operational tools for the Genie 3D Git safety architecture.

## Overview of Scripts

| Script | Purpose |
| :--- | :--- |
| **`snapshot.ps1`** | Takes an instantaneous, non-intrusive snapshot of all tracked and safe source files using an isolated temporary Git index. Does not modify your staging area. |
| **`watchdog.ps1`** | Runs in the background, monitors filesystem changes, and automatically triggers `snapshot.ps1` after 30 seconds of quiet. |
| **`git-safe.ps1`** | The destructive Git Guardian. Intercepts dangerous Git commands (`reset --hard`, `clean`, `restore`, `checkout -f`, `branch -D`), takes an emergency snapshot, and demands human authorization (`CONFIRM`). |
| **`install.ps1`** | Configures `core.hooksPath` to `.githooks`, verifies hooks and scripts, and tests the snapshot mechanism. |
| **`verify-recovery.ps1`** | Audits the entire recovery environment (tree hashes, tags, bundle backup, worktree build). |

## Quick Start

### 1. Run the Verification Audit
```powershell
.\scripts\git-safety\verify-recovery.ps1
```

### 2. Take a Manual Snapshot
```powershell
.\scripts\git-safety\snapshot.ps1 -Reason "Before experimental refactor"
```

### 3. Start the Background Watchdog
```powershell
.\scripts\git-safety\watchdog.ps1
```

### 4. Use the Git Guardian Wrapper
Instead of running raw `git <command>`, run:
```powershell
.\scripts\git-safety\git-safe.ps1 <command>
```
Safe commands pass through instantly; dangerous commands trigger an emergency snapshot and demand explicit human confirmation.
