# Surface v3 Stage 1 — immutable-source recognition and overlays

- Status: complete — analysis foundation, with documented recognition limits
- Updated: 2026-11-11, Europe/Prague
- Owner: Codex /root (single writer)
- Goal: implement proposal milestone 1: pure geometric detector adapters, multiscale source-referenced evidence/protection and inspectable overlays. Then report remaining stages, recommended next step and updated project outline.
- Acceptance: source geometry unchanged; deterministic supports; connected and source-scoped detections; ambiguity/limitations visible; known mechanical and organic/near-sheet negative controls; legacy v1/v2 regression; offline original-mesh overlay artifacts; context check honestly recorded.
- Scope: new surfaces/analysis_v3.py and source correspondence helpers if needed; new stage-1 tests and diagnostics/viewer; narrow surface/docs/cooperation updates. Existing features_v2 behavior remains unchanged. No correction/remeshing, general GIG persistence, app/editor/API integration, model inference, launchers or user asset changes.
- Baseline: main, extensive previously dirty/untracked work retained; latest prior owned design ref refs/autosave/surface-v3-audit-20261109. No other active source writer found in latest notes. Narrower AGENTS.md search in owned areas found none.
- Owned: this task; genie3d_api/surfaces/analysis_v3.py; tests/test_surface_v3_analysis.py; scripts/diagnostics/surface_v3_analysis_verify.py; scripts/diagnostics/surface_v3_analysis_review.mjs; docs/agent/SURFACE_V3_STAGE1.md. Shared docs/logs re-read before edits.

## Checkpoints

- Read safety/shared/current-state/workflow/proposal and current feature/proxy/evaluator diagnostic entry points. Required overview packet attempted; existing oversized packet fails. Selective source reads used.
- Stage 1 output is recognition evidence with preserve-only policy, not GIG or a reconstructed mesh. No recognition-to-correction call will be added.

## Validation

Final Stage1 tests pass within the156-test main-runtime/surface suite; baseline modeled memory removed, explicit zero-reported-RAM test retained. Full RAM-fix validation211focused checks and frontend build PASS. Earlier pre-pause receipts below remain historical.

- Checkpoint before pause: 15 new CPU unit tests PASS (11.617 s); memory availability is modeled in those small tests and explicitly labeled in the unit artifact. Existing six-module regression PASS 53 tests (38.071 s) with normal guards. AST of 3 new Python files and Node syntax/viewer build PASS. Unit-fixture preview inspected; actual browser interactions not run. Offline unit artifact output/verification/surface-v3-stage1-unit-20261111-a is not measured hardware or real-object qualification.
- User first deferred the measured run, then explicitly paused Stage 1 to inspect RAM guards and clarified their standing preference against RAM admission guards. No new Stage 1 implementation work or measured runs after pause. All owned test/tool processes finished; no geometry/app/model process remains owned by this task.

## Recovery / next action

User explicitly authorized resumption after RAM consistency fixes/report. Fresh4case run output/verification/surface-v3-stage1-real-20261111-b completes8.843s: boss6features/3derivedcircles, organic0features, panda1plane, car17planes. Source ordered arrays unchanged for all; both real input GLB byte hashes unchanged. Sampled analysis RSS437317632bytes, zero host reserve. Viewer bundle33,354,616bytes built; full original-triangle CPU previews inspected after improving camera/layout/opacity. Browser/native interactions unrun. SURFACE_V3_STAGE1.md records results, limits, all remaining stages and Stage2 recommendation. No correction or GIG implementation included.

Post-preview artifact regression PASS1test/1.837s; AST/Node syntax and86owned-document links/whitespace PASS. Final context check exits1 for236source fingerprint differences/stale generated index only; no broad refresh. Final artifact provenance.json records source/config/service/diagnostic/asset hashes, explicitly distinguishing final preview changes from the analysis run. Private-index Guardian checkpoint is saved under refs/autosave/ram-runtime-stage1-20261111; shared HEAD/index retained. Broader symmetry/ridge/semantic recognition remains deferred and explicitly documented. No task-owned process running.

## Handoff

User additionally requests remaining stages, recommended next step and updated project outline after Stage 1; include these in final docs/report. Production finishing remains unchanged.

Completed Guardian milestone a198f2e36b3dbb0a43b96e6c2cf63b5ffb91011e captures66named files, content verified against workspace with shared HEAD/index unchanged. Only broad whitespace finding is an existing STATE.md EOF blank line, retained. Final receipt-only descendant target is recorded in output/verification/ram-runtime-20261111-final/checkpoint.json; same refs/autosave/ram-runtime-stage1-20261111. Next work requires a new Stage2 task record, not resuming this completed analysis milestone.
