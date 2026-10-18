# CADFit generation option

- Status: complete (implementation; full-car acceptance unverified)
- Owner: Codex /root
- Updated: 2026-10-15
- Goal: CADFit toggle alongside UV textures in the right generation panel, wired through single-image and photo generation to optional mesh-only fitting before texture generation.
- Scope: generation controls/settings/request forwarding, isolated existing CADFit adapter integration, conservative geometry acceptance, focused tests/docs. No model inference, restarts, unrelated cleanup or Companion changes.
- Baseline: recovery/test-tree-candidate-3; extensive pre-existing changes preserved. Latest source snapshot 10a20cb155e35e6c480435dc754ee79c43c38023.
- Files: GenerationSettingsControls/useGenerationSettings/SegmentView/MultiImageInput/App, server/gen_runner/fusion_engine, new cadfit finishing helper, tests and maintained docs.
- Decisions: default off; preserve immutable original and fitting proposal; bounded one-worker CPU runtime with RAM reserve/timeout/cancellation; reject invalid or materially changed proposals. Fit before texture creation. Photographic non-regression required when cameras exist.

## Validation

- PASS `output/experiments/cadfit-runtime/Scripts/python.exe -m unittest tests.test_cadfit_finish tests.test_cadfit_resume`: 10 checks, final 1.070s. Covers exact/small fit acceptance, large shift/open/component/detail rejection, accepted worker parameters, failed fit/original preservation, photographic rejection, cancellation and memory admission, existing immutable resume.
- PASS `venv/Scripts/python.exe -m unittest tests.test_fusion_routes`: 7 checks, 7.610s, including enabled/default single-image and enabled photo request forwarding. All submit calls mocked; no inference.
- PASS `node --test --test-isolation=none tests/photo-generation-settings.test.mjs tests/multiview-submission.test.mjs`: 16 checks; verifies opt-in/restored/remembered state and actual photo multipart forwarding.
- PASS `npm run build`; targeted oxlint: no errors, existing unrelated hook/ref/control-regex warnings. React checklist reviewed switch semantics/keyboard behavior, callback dependencies and local preference storage.
- Initial sandbox runs failed on temporary-directory permissions and linked TypeScript cache; identical checks passed with approved access. No application defect inferred from those access failures.
- PASS final context refresh/check: 255 fingerprints. Five changed Python modules parse; bounded diff whitespace check passes.
- Full upstream fitting/GPU/interactive native acceptance NOT RUN: measured available RAM about 0.9 GiB, below unchanged 2 GiB reserve. No reserve lowered, app restarted or user model replaced.
- PASS `cargo build --release --features tauri/custom-protocol`: 2m17s; normal app.exe rebuilt with final frontend. No app restart, owned builds/tests or inference workers remain running.

Existing upstream adapter has synthetic-only evidence and a full-car timeout; this task does not claim real-car finishing acceptance.

## Next action

User can save/close and reopen Genie3D normally, then enable CADFit under UV Textures. With at least 2 GiB free RAM and a valid closed mesh, run representative fitting/UV comparison and inspect original versus proposal. Real-car quality remains unverified. Guardian milestone 2d3a03e4acd3ad0a547a4da0a1681c59f6388db2; final source/docs snapshot follows using the same ref.
