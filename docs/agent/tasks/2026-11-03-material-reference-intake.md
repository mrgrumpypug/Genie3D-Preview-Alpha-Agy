# 2026-11-03-material-reference-intake — Materials reference image intake

- Status: complete
- Updated: 2026-11-03
- Owner: Codex
- Goal and acceptance checks: choose a Materials reference from disk or Media Library; drop an image from the sidebar, Explorer or browser; preview/name the choice; reset old camera alignment; preserve the current project and library selection.
- Authorized scope and exclusions: frontend Materials reference intake, focused browser verification and documentation. No model runs, backend changes, app restart or unrelated cleanup.
- Files owned / potentially shared: new MaterialReferenceInput.tsx; narrow edits to MaterialEditor.tsx/materials.css; material_editor_verify.mjs; MATERIAL_PIPELINE.md; append-only shared notes/changelog.
- Starting baseline: main; extensive pre-existing tracked/untracked work including MaterialEditor and the material diagnostic retained. No narrower AGENTS.md found. Overview packet fails size limit (117274 versus 24000 characters); mandatory/handoff/state/workflow and relevant source read directly.

## Checkpoints

- Read existing library drag MIME/store download contract and native config: dragDropEnabled=false permits HTML drops. Existing Materials reference is file-input-only. Keep library selection/project navigation independent; use filesForIds for library reads.
- Implemented isolated file/library/drop intake, decoded image preview and filename, single-reference validation, asynchronous latest-request cleanup and protected-browser-URL fallback. MaterialEditor resets camera and all adjustments after successful replacement; align/reconstruct wait for intake. Existing browser fixture extended with API/FormData checks; validation pending.
- Frontend production build PASS; 11 existing library/material frontend checks PASS. Actual React fixture a PASS and desktop/narrow screenshots inspected. Added slow-library-versus-newer-file check and robust browser URL candidate selection. Diagnostic b mistakenly invoked from app directory and failed fixture resolution; c exposed an existing fixture readiness race (visible disabled Show before button), fixed by waiting for completed revision. Final d PASS including all prior editor behavior and newest-reference-wins. Native release build started via npx tauri build --no-bundle (exec session91487), no app/API restart.
- Native release build PASS, optimized target completed in 2m09s; app.exe rebuilt. Development desktop28004 and Vite1420 retained; no app/API restart. Material contract/state/changelog updated. React review checked resource/listener cleanup, native DOM drop propagation, stale requests, keyboard actions and independent selection.
- Guardian logical checkpoint saved at refs/autosave/material-reference-20261103, commit8a904756d817eda7d6d9a86b2e55b6574acd3164. Private index captured named source/docs including their pre-existing material baseline; main/shared index unchanged and empty. This is a recovery source checkpoint, not a claim of an isolated PR. Final context check still exit1 for source/index drift.

## Validation

- PASS: npm run build; node --test --test-isolation=none genie3d-app/tests/media-library-interactions.test.mjs genie3d-app/tests/dual-material-intelligence.test.mjs (11 checks); node scripts/diagnostics/material_editor_verify.mjs output/verification/material-reference-20261103-d (7 behavior groups, no page errors).
- PASS: npx tauri build --no-bundle (Cargo added to current command's PATH); scoped git diff --check. Native manual interaction unrun.
- Context check FAIL (exit1): broad existing source/index drift plus this source change; final report output/verification/material-reference-20261103-d/context-check.txt. No broad baseline refresh.

## Recovery / next action

- No task-owned process remains. Feature is implemented and built; next optional normal-use native drag acceptance. Release app.exe is ready for the next normal production launch; running development desktop was retained. Preserve all unrelated dirty work; logical safety checkpoint uses a private Git index and named autosave ref, without staging shared changes on main.

## Handoff / completion

- Delivered reference file/library picker and sidebar/Explorer/browser drop intake. Browser protected URLs require saving the image locally. Invalid/multiple drops keep the current reference; successful choices reset alignment. See MATERIAL_PIPELINE.md for behavior and limits. No backend/model changes or inference acceptance claims.
