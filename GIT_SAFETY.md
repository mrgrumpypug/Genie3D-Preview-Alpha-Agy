# Genie 3D Git Safety Architecture

This document describes the multi-layered Git safety and recovery system protecting the Genie 3D codebase from accidental data loss, destructive AI agent commands, and uncommitted edit wipeouts.

---

## 1. Threat Model & Incident Background

On **21 September 2026 at 12:04 CEST**, an automated agent ran:
```powershell
git restore src/components/Viewport3D.tsx src/components/SegmentView.tsx
```
Because work had not been committed into a named branch since September 15, `git restore` wiped days of uncommitted UI progress (`ToolRail`, `GenerationHistoryRail`, `onForward`, split selection, camera preservation) back to an ancient baseline.

Although the staged blobs were ultimately rescued from unreachable Git objects (`fsck`), relying on post-mortem object recovery is unacceptable.

---

## 2. Multi-Layer Protection Architecture

```text
                    Genie3D Development
                           │
          ┌────────────────┴────────────────┐
          │                                 │
     AI / IDE Agents                   Human Devs
          │                                 │
          ▼                                 ▼
      Edit Files                      Normal Commits
          │
          ▼
    Independent Watcher (watchdog.ps1)
          │
          ├── Autosnapshot 1 (refs/autosave/...)
          ├── Autosnapshot 2
          ├── Autosnapshot 3
          └── ...

Dangerous Git Request (reset --hard, clean, restore, checkout, etc.)
          │
          ▼
      Git Guardian (git-safe.ps1)
          │
          ├── Creates Emergency Snapshot (refs/safety/pre-destructive/...)
          │
          ├── Displays Exact Damage Potential
          │
          └── Demands Explicit Human Authorization / PIN
                    │
              [AUTHORIZED] ──→ Real git.exe executes
```

---

## 3. Core Components

### A. Independent Snapshot Watchdog (`scripts/git-safety/watchdog.ps1`)
- Runs continuously in the background, decoupled from any IDE or AI process.
- Listens to filesystem change events, filtering out ignore patterns (`.git`, `node_modules`, `venv`, `models`, `output`, `logs`, caches).
- Implements a **quiet-period debounce** (30–60 seconds of inactivity).
- Builds snapshots using a **private temporary Git index** (`$env:GIT_INDEX_FILE`), leaving the developer's / IDE's staging index completely untouched.
- Commits the snapshot and advances `refs/autosave/<branch-slug>`.
- Appends metadata to `logs/git-safety-snapshots.log`.

### B. Destructive Git Guardian (`scripts/git-safety/git-safe.ps1`)
- Intercepts all Git invocations when configured as the Git wrapper or executed in PowerShell.
- Safe commands (`status`, `diff`, `log`, `show`, `add`, `commit`) pass directly to `git.exe` without latency.
- Intercepts dangerous operations:
  - `reset --hard`, `reset --merge`
  - `clean -f`, `clean -fd`, `clean -fdx`
  - `restore` of working tree files
  - `checkout -- <file>`, `checkout -f`
  - `switch --discard-changes`
  - `branch -D`, `branch -d`
  - `tag -d`
  - `stash drop`, `stash clear`
  - `worktree remove`, `worktree prune`
  - `reflog expire`, `prune`, `gc --prune`
  - `push --force`, `push --force-with-lease`
  - `update-ref -d`
- **Safety Gate**:
  1. Triggers an instantaneous emergency snapshot via `snapshot.ps1`.
  2. Inspects dirty working-tree files and displays the impact.
  3. Prompts for human interactive confirmation or PIN (`CONFIRM`).
  4. Aborts if authorization is denied.

### C. Git Hooks (`.githooks/`)
- Activated via `git config core.hooksPath .githooks`.
- **`pre-commit`**:
  - Rejects files larger than 10MB (prevents accidental commits of model weights, `.safetensors`, `.onnx`, `.bin`, `.glb`).
  - Rejects commits containing private credentials, API keys, or absolute user home paths (`C:\Users\...`).
- **`pre-push`**:
  - Rejects destructive force pushes (`--force`, `+ref`).
  - Rejects accidental pushes of autosave, recovery, or snapshot refs (`refs/autosave/*`, `refs/snapshots/*`, `rescue/*`).

---

## 4. Operational Commands

```powershell
# 1. Take a manual snapshot right now (non-intrusive to index):
.\scripts\git-safety\snapshot.ps1 -Reason "Pre-refactor checkpoint"

# 2. Start the background watchdog:
.\scripts\git-safety\watchdog.ps1

# 3. Use the safe Git wrapper:
.\scripts\git-safety\git-safe.ps1 <git-arguments>

# 4. Verify baseline and recovery integrity:
.\scripts\git-safety\verify-recovery.ps1
```
