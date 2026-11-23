# Cookie cutter first-screen composer

- Status: complete
- Updated: 2026-11-07 Europe/Prague
- Owner: Codex
- Goal and acceptance: Selecting Cookie cutter stays on the first screen as a removable tool pill like Batch; drag/drop/paste/file/library intake and a prompt proceed into the cutter editor with the intended source. Prompt generation uses the chosen local image model. Verify no accidental reconstruction, media import or project mutation; retain existing cutter editing/export and Batch behavior.
- Authorized scope: Narrow composer/App wiring, cutter intake/prompt adapter, tests/diagnostics and maintained docs. Reuse existing text2image/segmentation hardware lifecycle. No reconstruction/surface redesign, model download, server restart or destruction of current work.
- Shared files: App.tsx, DropZone.tsx and ModelPicker.tsx already have extensive unrelated changes; re-read before patches. Owned new helper, narrow original cutter workspace/fixtures/tests/diagnostic changes and this task. Original cutter task remains historical completed evidence.
- Baseline: main, extensive pre-existing dirty source including new Surface implementation. Prior latest handoff reports no owned Surface job; do not infer user app state. No reset/restore/broad staging. Original cutter checkpoint d895a74388ccade3d5ebed069b9d32dfb9434a7f retained.

## Checkpoints

- Read MANDATORY/AGENTS, current state/index/shared handoff/latest updates, original cutter task, workflow and operations. Source confirms menu immediately opens modal, Batch has dedicated staged intake/pill. Existing `/text2image` accepts selected model plus optimizer disable; cutter prompt generation must bypass 3D view compilation and keep result outside project store.
- Implemented independent cutter selection/pill/clear/chooser, per-tool staged File state and explicit image/prompt handoff. Prompt adapter reuses selected local image model with flat-silhouette instructions/optimizer=false, abort/error/retry ownership. Cutter ModelPicker filters text-to-image models, stays available outside legacy mode, and hides 3D View instructions. Existing normal/Batch controls retained.
- Frontend builds PASS;36focused checks PASS (16cutter +20Batch). Existing callback-extraction fixtures initially lacked new false/undefined props; corrected fixture defaults rather than changing Batch semantics. Scoped new-feature lint clean; shared DropZone/ModelPicker retain pre-existing React warnings; removed newly redundant cookie prop-sync effect.
- Browser c PASS actual React/DropZone/worker under Strict Mode: mode stays on home; picker/drop/replacement/multiple rejection/paste → editor; prompt uses selected9B exactly once with no project/media/3D mutation; busy/invalid image/retry/late-close and Batch/mobile checks pass,0pageerrors. a cold-page load timeout and b model-button locator mismatch were harness-only, corrected with DOMContentLoaded and explicit cutter model accessible label. Desktop/mobile screenshots inspected.
- Browser d now explicitly disables legacy mode and qualifies one actual local FLUX4B prompt after fixture scenarios. API was healthyIDLE,6.63GiBavailableRAM,4Binstalled/adapteravailable/Tight preflight before admission. Existing hardware guard/lifecycle unchanged. Running session70636, output `output/verification/cookie-cutter-composer-20261107-d`; no concurrent inference/native build started.
- Overview task packet refused122491characters/24000limit; selective source reads continued. Source overlap with completed Surface checkpointdcf187c41051e7aadeeb193b847bdf32319cd689 reviewed and retained.
- Browser d PASS explicitly legacy-off plus one actual local FLUX4B star request200, expected model4B, generated PNG→40-point outline→validated cutter/actual Three preview; screenshots inspected. All6behavior groups/0errors, no original project/media mutation. API returned healthyIDLE with3.75GiBavailableRAM. No extra competing model, download or runtime changes.
- Expanded final regression52checks PASS across cutter16/Batch20/multiview16. Multiview callback extraction required absent cookie-mode defaults, like Batch; no behavior gate weakened. Existing editor/export/native-adapter browser b PASS all5groups/0errors, including exact-size STL, keyboard/pointer/history/draft/native cancellation/failure behavior. Its a cold full-load timeout was harness-only, corrected to DOMContentLoaded. Native19605 remains pending.
- Contract/INDEX/STATE/changelog updated to composer entry and prompt behavior. React review covers independent staging, project naming bypass, selected image-model filtering, StrictMode duplicate admission, abort/late-response and retry; scoped cutter code lint clean. Shared files retain existing lint warnings, no unrelated refactor.
- Native release19605 PASS1m34s, including final frontend build; rebuilt normal `genie3d-app/src-tauri/target/release/app.exe`. No application/API restart. Final context audit exit1 retains broad existing source drift/stale generated index; report in composer d/context-check.txt, no broad refresh. Full HEAD diff check additionally sees an existing STATE EOFblank; bounded source/change comparison against preserved Surface checkpoint is checked separately. No task-owned job/browser/server/build remains. Guardian checkpoint follows.

## Validation

- PASS: `node --test genie3d-app/tests/cookie-cutter.test.mjs genie3d-app/tests/batch-review.test.mjs genie3d-app/tests/multiview-submission.test.mjs` (52); frontend builds; composer c/d (5fixture +1real group/0errors); existing editor/export browser b (5groups/0errors); `npx tauri build --no-bundle` (Cargo in PATH). Context audit FAILexit1 for existing broad drift/stale index, retained rather than broadly refreshed. Physical native input/slicer/printing unrun.

## Next action

- Implementation/qualification complete. In the updated UI select Tools → Cookie cutter, drop/paste/choose an image or enter a prompt, then press Enter/arrow. A packaged current session needs a normal reopen to load the rebuilt binary; no forced restart performed. Guardian checkpoint receipt is appended below. No owned process remains.

## Completion

- First-screen composer now owns cutter selection and independent staged source; prepared image or chosen-model generated silhouette opens in the original cutter editor. Editing/geometry/export retained. Failed/cancelled operations do not replace the active project, and Batch/multiview routing remains qualified. Existing Surface/concurrent work preserved. No backend/model architecture or installation changes.

- Final source/change diff against preserved Surface checkpoint PASS; the STATE EOFblank is unchanged there. Guardian checkpoint saved at refs/autosave/cookie-cutter-composer-20261107, commit107587b93ef0c1e6a8be6f95e3dd67b4c1c9d054, standard private-index safety snapshot. Existing Surface checkpoint remains retained separately. Main/shared index unchanged.
