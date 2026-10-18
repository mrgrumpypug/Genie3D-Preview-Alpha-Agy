# 2026-10-18-generation-settings-panel

- Status: complete
- Owner: Codex
- Objective: matching Fusion/single-image right panels; independent resolution presets and generation presets; per-photo Hunyuan settings wired through API and cache reuse.
- Scope: GenerationSettingsControls/useGenerationSettings, new shared controls, MultiImageInput, App multipart serialization, server/gen_runner/fusion_engine; focused tests and documentation. No model lifecycle, memory guard or native restart changes.
- Baseline: clean codex/independent-recovery-20261017; latest shared updates reviewed; no narrower AGENTS found.
- Decision: Apply to all checkbox; unchecked shows photo disclosures. Photo-keyed overrides are converted to upload-order records, then source hashes before engine sorting. Automatic four-candidate cap retained; evidence-only photos do not gain inference jobs.
- Validation planned: frontend build, behavioral settings tests, route/engine parameter/cache checks, context check, browser review when available.
- Next: implement independent presets and right panel, then wire validated per-photo settings and cache identity.
- Context: default overview packet exceeds 24000-character limit (84128); targeted source/docs read instead.

## Implementation checkpoint
- Shared components and complete API/job/worker/cache wiring implemented. Frontend build and21 tests PASS; backend fixture corrected (raw-byte fake replaced by PNG); rerun finishing. Browser actual React controls confirm independent generation preset and resolution plus image disclosures at320px. Temporary review-only page created locally, remove before final checkpoint. Next verify per-photo edits and final backend/build/context checks.


## Final validation / handoff
- PASS22 frontend: node --test --test-isolation=none genie3d-app/tests/fusion-settings-controls.test.mjs genie3d-app/tests/generation-resolution.test.mjs genie3d-app/tests/photo-generation-settings.test.mjs genie3d-app/tests/multiview-submission.test.mjs. Independence, custom resolution persistence, multipart JSON and restored source behavior verified.
- PASS18 backend: venv/Scripts/python.exe -m unittest tests.test_fusion_settings tests.test_fusion_routes tests.test_fusion_integration. Actual engine fixture verifies distinct source-bound steps/guidance reach candidate workers after sorting, plus identity/cache helper and HTTP validation tests. Model-free; no GPU generation claimed.
- PASS npm run build --prefix genie3d-app (existing manifold externalization/chunk warnings). Initial unused-import TypeScript failure corrected. Initial backend fake-photo fixture failure corrected to real PNGs; final reruns pass.
- Browser rendered actual shared components at320px: Custom opens octree, Low inference preserves384 resolution, separate photo sliders/presets/disclosures, keyboard changes photo1 to55 steps while photo2 remains40. Native range fill changed only DOM initially; verified actual React numeric text/state with keyboard afterward. Screenshots in output/verification/settings-panel-20261018/{shared-panels,per-image}.png. Temporary fixture files/tab removed.
- React review: shared controls extracted, typed props, functional state updates, stable photo keys, labelled native ranges/selects, aria-pressed segments, native disclosure keyboard support, fieldset busy disabling, accessible switches; no extra dependencies.
- PASS context269 fingerprints after reviewed architecture/operations updates; diff whitespace PASS. Docs/changelog updated.
- Verified workspace API39196/parent39656 under native40380 and IDLE, then refreshed only that backend pair. Supervisor replacement27872 healthy/IDLE; live OpenAPI exposes image_settings. Desktop40380 remains open, Vite1420 unchanged; no model job/native rebuild/desktop restart or owned background process.
- Next: user can use updated development controls. Full GPU run with per-image overrides and packaged release rebuild remain unrun; automatic candidate cap stays four. Logical checkpoint through Git Guardian follows; no push requested.

- Final review fixed the newly-added-photo fallback to emit only steps/guidance (never the global octree property). Dedicated behavioral component callback regression passes; final frontend22/build rerun PASS.
