# 2026-11-17-popup-rollback — Revert rejected popup redesign

- Status: complete
- Owner: Codex /root
- Updated: 2026-11-17
- Goal: undo the preceding popup task completely in source and product behavior; restore the pre-task menu hierarchy, layout, styling and pairing implementation. No new fix or redesign is authorized in this rollback.
- Scope: exactly the prior24 scoped files; preserve pre-existing uncommitted work. Retain historical evidence and append a retraction in shared logs. Do not restart/stop the user's running debug app.
- Preservation: independent copies of all24 current files, built frontend and release binary saved under output/verification/popup-layout-rollback-20261117/preserved before any rollback edit. All24 current files match our checkpoint a2dc4fc17dbd9c58f82dce316314211b8ff6d19c after newline normalization, so no later source edits are being discarded.
- Restore evidence: five exact pre-task source copies in output/verification/popup-layout-20261117; original desktop_popup.rs from unchanged pre-task HEAD; inverse only our exact documentation blocks, with original architecture paragraph verified in earlier isolated snapshot c546dd71666b74824d954b5d392a74af4bc77d3a.
- Next: restore/verify exact source, archive task-created files, rebuild frontend and release, run context check, record completion and scoped Guardian checkpoint.


## Completion and verification

- Restored GenieLinkPanel.tsx, ModelPicker.tsx, RemotePairing.tsx, main.tsx and lib.rs byte-for-byte to their pre-task saved copies. This preserves the pre-existing uncommitted edits in those files. desktop_popup.rs matches its pre-task HEAD content after newline normalization.
- AGENTS.md, ARCHITECTURE.md, DECISIONS.md and STATE.md match the earlier shared snapshot c546dd71666b74824d954b5d392a74af4bc77d3a after newline normalization. Removed our added behavior/rules; original cascading model menus and original pairing presentation are active again. Ten new implementation/diagnostic files archived outside active source. Historical task is explicitly rejected/retracted.
- PASS: `npm run build --prefix genie3d-app` and `cargo build --manifest-path genie3d-app/src-tauri/Cargo.toml --release --bin app` (optimized rebuild1m08s), replacing the rejected frontend/release build with the restored implementation.
- PASS:48 existing tests across genie-link, direct-companion, peer-connectivity, cookie-cutter, model-appearance and companion-light suites.
- `python scripts/agent_context.py check`: exit1 for existing broad source-fingerprint drift/stale generated index only. No broad refresh. Output saved with rollback evidence.
- No explicit application/backend stop/restart command was run. The running application is the development build; its watcher may reload source. No real phone/model inference was run.
- Recoverable rollback checkpoint: refs/autosave/popup-layout-rollback-20261117; isolated-index Guardian receipt output/verification/popup-layout-rollback-20261117/checkpoint.json. Shared HEAD/index preserved. Rejected source/build artifacts remain independently archived under the same evidence directory for recovery, not in active source.
- No remaining rollback work. Do not resume the rejected implementation or apply another redesign without a new user request.
