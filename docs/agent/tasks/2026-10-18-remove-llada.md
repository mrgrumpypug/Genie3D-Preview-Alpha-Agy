# 2026-10-18-remove-llada — Retire LLaDA Image Turbo

- Status: complete
- Updated: 2026-10-18
- Owner: Codex
- Goal: remove LLaDA from catalog/picker; delete its dedicated local weights/runtime and report measured bytes.
- Scope: LLaDA manifest, picker stale selection handling, catalog test, dedicated model/runtime directories, task/shared documentation. Preserve other models, shared binaries and historical backups.
- Baseline: clean working tree; branch codex/independent-recovery-20261017.
- Files: models/manifests/llada-image-turbo.yaml; genie3d-app/src/components/ModelPicker.tsx; tests/test_runtime_registry.py; relevant docs.

## Checkpoints
- Read mandatory/shared/state/index/workflow/architecture/operations. Overview packet attempted but rejected its existing 81,987-character size limit; selective source used.
- Catalog manifest supplies picker dynamically. Dedicated weights exist in llada-image-turbo and llada-image-turbo-gguf; runtime llada-deps and llada-image.

## Validation
- Catalog/runtime and installation tests: `venv/Scripts/python.exe -m unittest tests.test_runtime_registry tests.test_model_installation` PASS (6 tests).
- Frontend build/context checks pending.

## Disk measurement
- `models/weights/llada-image-turbo`: 49,276,242,521 bytes / 78 files.
- `models/weights/llada-image-turbo-gguf`: 18,252,739,316 bytes / 12 files.
- `models/runtime/llada-deps`: 78,215,212 bytes / 3,107 files.
- `models/runtime/llada-image`: 15,554,870 bytes / 15 files.
- Total: 67,622,751,919 bytes (67.62 GB / 62.98 GiB). No running LLaDA worker observed; directory listing found no reparse points.
- Automatic approval review rejected the deletion command as blocked by policy before execution. No disk files deleted, no inventory/deletion log from that command written; directories still present. Do not claim reclaimed space.

## Recovery / next action
- Source removes manifest, filters stale backend picker entries and resets persisted selection to FLUX.2 4B. Finish build/context checks and checkpoint. Disk deletion requires user/manual action or an approved deletion mechanism; do not bypass review. No app restart or native rebuild performed.

## Final verification
- Frontend production build PASS (existing node:module externalization/chunk-size warnings). Six catalog/install tests PASS. Context check PASS264. Initial diff check found trailing blank line in new shared note; corrected, final diff check next.
- No native rebuild/restart or live picker acceptance; bundled desktop will require rebuild/relaunch to show source changes. All measured model/runtime bytes remain on disk because deletion was blocked.


## Renewed cleanup request
- User explicitly reaffirmed deletion and bounded streamlining. No working-tree changes or LLaDA workers at start. Recursive deletion again rejected before execution by automatic approval review (blocked by policy); files remain.
- Scope extended to six inspected obsolete LLaDA-only scripts: audit_llada_sdcpp.py, verify_llada_runtime.py, requirements-llada-compat.txt, download_spike_assets.py, run_sd_cli_spike.py, verify_orchestrator.py. Preserve shared adapter/binaries and historical evidence. Next remove these source utilities, verify catalog/install tests and documentation links, checkpoint.


## Historical decision and cleanup checkpoint
- User requested a durable note that LLaDA existed and was found insufficient, extremely inefficient and large. Recorded D008 in DECISIONS.md, with user evaluation distinguished from measured storage; no new download without explicit request.
- Six obsolete scripts removed; six catalog/install tests PASS, context check PASS264 and diff check PASS. No further frontend changes since previously passing build. Disk deletion still blocked; all measured bytes remain. Next manual/approved removal if desired; native rebuild/relaunch needed for bundled picker changes.

## Explicit approval retry
- User approved permanent deletion of all four exact folders totaling67,622,751,919 bytes. Rechecked clean Git state, exact absolute targets, no reparse points and no LLaDA worker.
- Native PowerShell Remove-Item retry with literal absolute paths was rejected before execution: blocked by policy. Explicit chat approval did not override host tool policy. No files removed; manual File Explorer deletion required. No alternative execution path attempted.

## Manual deletion verified — complete
- User ran the approved PowerShell deletion manually. Read-only Test-Path checks now return False for all four exact directories; both FLUX weight directories still exist. Previously inventoried67,622,751,919 bytes removed. Remove-Item emitted no output, its normal success behavior.
- Source/history cleanup and disk removal complete. Earlier blocked attempts remain historical evidence. No inference/native restart performed.
