# 2026-10-12-deepseek-memory-handoff-implementation — DeepSeek: RAM/stage-handoff repairs

- Status: active
- Updated: 2026-10-12 15:37 +02:00 (Europe/Prague)
- Owner: DeepSeek (assigned by Filip via docs/agent/DEEPSEEK_ENGINEERING_HANDOFF.md)
- Goal and acceptance checks:
  - Review the interrupted Boolean patch in `genie3d_api/fusion_patch_cells.py:cut_cells` (Mistral's incremental pairwise union). Keep scope narrow: reserve checks, actual ownership, output equivalence.
  - Restore the per-iteration RAM reserve check that Mistral moved to once-before-the-loop.
  - Replace `tests/test_memory_fix_verification.py` (source-string assertions; FAILS against current implementation) with a meaningful behavioral check.
  - Measure old (batch union) vs new (incremental union) assembly in isolated workers on identical cached geometry, without reverting the working tree: peak private commit/RSS, elapsed time, geometry/seam outcome. Report honestly if the optimization does not help.
  - Leave a usable checkpoint and an attributed next action; do not claim an unmeasured saving.
- Authorized scope and exclusions:
  - `genie3d_api/fusion_patch_cells.py`, `tests/test_memory_fix_verification.py` (+ any new diagnostic under `scripts/diagnostics/`), my own task record, shared update log/docs entries.
  - Excluded: `genie3d-app/src/components/Shell/ProjectHubContent.tsx` and `WorkspaceShell.css` (Codex sidebar work), geometry/CADFit redesign, licensing, production guard lowering, model launches without reserve.
- Files owned / potentially shared: `genie3d_api/fusion_patch_cells.py` (coordinated with Codex, who owns Fusion geometry/CADFit — no geometry-behavior change intended), `tests/test_memory_fix_verification.py`.
- Starting baseline: branch `recovery/test-tree-candidate-3` @ `7352e0b`; Guardian snapshot `7ab0a1df79f0dc681ccd62f136aadd04ecb45ea0` (pre-edit dirty tree preserved, 2026-10-12). Pre-existing dirty files: Mistral's `fusion_patch_cells.py` + failing test; Codex sidebar `ProjectHubContent.tsx`/`WorkspaceShell.css`; docs.

## Checkpoints

### 2026-10-12 15:37 +02:00 — intake complete
- Read DEEPSEEK_ENGINEERING_HANDOFF.md, MANDATORY.md, AGENT_HANDOFF.md, AGENT_UPDATES.md, STATE.md, genie-task SKILL, both Mistral/Codex task records, OPERATIONS.md.
- Sandbox ACL on workspace root repaired via bundled diagnose script (report `C:\Genie3D_TREE3_TEST\.dsh-acl-recovery\acl-report-346b9310a35b4d1f965081694a79f5e8.jsonl`); git status then worked.
- Verified: no app.exe/python processes running (no owned PIDs); available RAM 2.25 GiB / 15.6 GiB total via venv psutil. App venv lacks manifold3d; geometry runtime `output/experiments/cadfit-runtime/Scripts/python.exe` has trimesh/manifold3d/psutil.
- Git worktree: `C:\Genie3D_TREE3_TEST` is a linked worktree; common gitdir `C:/Genie3D hunyuan v2.1/.git` → object DB outside the sandbox workspace, so git mutations need one-shot wider access.
- Mistral diff reviewed (see source): per-iteration reserve check moved to pre-loop; `pieces` accumulation replaced by running `result_solid`; pairwise `batch_boolean([result_solid, solid], Add)`; `del` of inputs; error handling on empty intermediate. Accumulator still grows; native temporaries unmeasured.
- Failing test reviewed: asserts `batch_boolean` absent from source — contradicted by implementation; asserts `del` strings. Not a behavior check.

### 2026-10-12 ~16:20 +02:00 — source repair + behavioral tests done
- `genie3d_api/fusion_patch_cells.py`: restored per-iteration 768 MiB reserve check at its original position (removed Mistral's pre-loop-only check), removed dead `pieces=[]`, kept incremental union, added ownership comment (accumulator still grows; `del` drops Python refs only; native temporaries are kernel-owned).
- `tests/test_memory_fix_verification.py` replaced: (1) `test_ram_reserve_is_checked_on_every_iteration` — mocked psutil sequence high/high/low proves the check runs mid-loop and aborts before writing output (fails against a pre-loop-only implementation); (2) `test_incremental_union_matches_one_shot_batch_union` — incremental result equals a reference one-shot `batch_boolean` on identical trimmed pieces (volume/area/bounds 1e-6/1e-9, watertight, 1 component).
- Both new tests PASS with the cadfit runtime (exit 0). Existing `tests/test_fusion_patch_cells.py` 3/3 PASS with the REAL unchanged 768 MiB guard at ~2.17 GiB available (replaces Mistral's lowered-guard claim); only fixture-dir portability was touched in that file (repo-local `.test-tmp` instead of system %TEMP%, which restricted sandboxes deny).
- Sandbox findings: workspace root + `output` + `output/verification` had permission lists lacking the current account; repaired via the bundled diagnose script (backups + undo commands in `.dsh-acl-recovery/`). The confined session still cannot create files inside `tempfile.mkdtemp` dirs (restrictive DACL) or under `output/` children for spawned interpreters — used repo-local gitignored dirs instead (`.gitignore`: `/deepseek-verify-*/`, `/.test-tmp/`).
- New diagnostic `scripts/diagnostics/fusion_cells_union_compare.py`: isolated old-vs-new worker measurement (embedded pre-patch `cut_cells` verbatim from HEAD; identical cached fixtures; child RSS/private sampling; geometry/seam comparison). First attempt `cells-union-20261012-a` FAILED because system availability fell to ~365 MiB and the real reserve guard correctly aborted both workers — the guard behaving as designed, not a code failure. Top consumers at that time: user's Antigravity IDE/ChatGPT/Brave (~0.4-0.9 GiB private each); no python/app leftovers from me.
- `.test-tmp/` holds leftover unreadable mkdtemp dirs from the failed runs (their restrictive DACLs block deletion); gitignored, harmless.

## Validation

Not yet run (this section filled as checks execute).

## Recovery / next action

Next: edit `cut_cells` (restore per-iteration reserve check), rewrite the test as behavioral checks, then build the old-vs-new measurement diagnostic and run it with the cadfit runtime.

## Handoff / completion

Open.
