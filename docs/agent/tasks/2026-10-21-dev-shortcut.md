# Current repository development desktop shortcut

- Status: complete
- Updated: 2026-10-21
- Owner: Codex
- Objective: create a desktop shortcut for the user's existing launch.ps1 -Dev workflow.
- Scope: new Windows .lnk and documentation only; no launcher/source changes or app execution.
- Baseline: main; installer-feedback documentation changes already present and preserved.
- Files: desktop Genie 3D Dev.lnk, this task, operations/changelog/agent update notes.
- Decision: invoke Windows PowerShell with -NoProfile -ExecutionPolicy Bypass -File pointing to the current repository launch.ps1, followed by -Dev; repository working directory and existing app icon.
- Evidence: inspected launch.ps1. Its Dev branch calls Stop-AllGenieProcesses before npx tauri dev; user informed to save first. Shortcut creation does not execute it.

## Validation / next action

- Created Desktop Genie 3D Dev.lnk; readback verifies PowerShell target, quoted current-repo launch.ps1 path, -Dev, working directory, icon and minimized window. No existing shortcut overwritten.
- No app launch test, to avoid process interruption. Documentation checks recorded in agent updates.
- No owned process or Git mutation planned.
