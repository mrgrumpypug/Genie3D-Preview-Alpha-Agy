# 2026-10-18-native-worker-crash — contain and recover native candidate crashes

- Status: complete (bounded mitigation/recovery; full-generation acceptance outstanding)
- Updated: 2026-10-18
- Owner: Codex
- Goal and acceptance checks: prevent one native Hunyuan worker crash from immediately discarding the run; bounded recovery, actionable stage errors, durable crash diagnostics, behavioral process/recovery tests.
- Authorized scope and exclusions: isolated worker, candidate stage boundary, error formatting and focused tests/docs. Preserve photo inputs, existing candidates, chosen seed/resolution/steps. User explicitly rejects RAM safeguard changes: leave admission and pressure guards unchanged. No dependency upgrade or broad architecture change.
- Files owned / potentially shared: genie3d_api/isolated_worker.py, error_formatter.py, fusion_engine.py; focused tests and this task. worker_pressure.py and admission code unchanged.
- Starting baseline: clean worktree on codex/independent-recovery-20261017.

## Checkpoints

- Latest seven-photo run completed DA3 and two Hunyuan candidates; third worker exited with Windows code 3221225477. Windows Application event identifies torch_cpu.dll / 0xc0000005. Native stack/root cause not captured; memory exhaustion is not proven. Completed evidence and both prior GLBs remain on disk.
- Source inspection: each candidate already owns a disposable process; teardown reaps its job tree. Resource errors cross the protocol, other RuntimeErrors lose useful display detail. Commit guard currently ignores exhausted commit when physical RAM is above reserve. Admission timeout proceeds regardless of headroom. Existing previous-state reuse is present, not full durable queue recovery.
- Planned bounded mitigation: limit CPU pools in disposable Hunyuan workers, capture native faults locally, retry only one native candidate crash in a fresh single-thread worker after existing cleanup; retain typed error and candidate context across process boundaries. Never retry resource/quality errors or cancellation. No new RAM limits or guard changes; earlier combined patch was rejected before application.

## Validation

- PASS35: `venv/Scripts/python.exe -m unittest tests.test_isolated_worker tests.test_worker_pressure tests.test_fusion_integration tests.test_hunyuan_memory tests.test_fusion_routes`. Actual Windows hard process exit/cleanup; typed nested protocol; single retry and same input/settings; no retry for cancellation/resource/quality; retained candidate bytes and failed-stage journal all verified.
- PASS real two-thread and one-thread Hunyuan load/encoding/first-inference-step diagnostics, both exit0. Local evidence: output/verification/native-worker-20261018-a/worker.log and native-worker-20261018-b/worker.log. Used the third candidate's saved input with the existing comparison script's child-only entry, CPU pools2/1 and interop1; 40steps/256/guidance6, diagnostic seed0. Stops intentionally after one step: no full candidate/export/Fusion acceptance claimed. No additional RAM cutoff used.
- Both diagnostic processes exited; no owned model worker remains. Confirmed IDLE and exact workspace-backed API owner before backend-only refresh: old31888 exited, supervisor replacement40140 reports health ok/IDLE. Desktop28492 stayed open. Fresh children and API now read changed source; no native/frontend build required.
- PASS: `python scripts/agent_context.py check` (264 fingerprints after reviewed operations update/refresh), `git diff --check`. Full user generation not rerun; native PyTorch root cause remains unproven.
- Initial overview packet failed existing 24000-character limit; specific source and operations docs read instead.

## Recovery / next action

Next normal generation exercises the production recovery. If a native crash recurs, inspect its local spec-*.worker.log (faulthandler stack), stage state and retry log; do not classify as OOM without evidence or alter RAM guards. Existing previous-state reuse can retain completed candidates; no durable automatic job resume UI is promised. No owned background process. Logical source/docs checkpoint through Git Guardian.
