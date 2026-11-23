# 2026-11-06-cookie-cutter — Image to printable silhouette cutter

- Status: complete
- Updated: 2026-11-06
- Owner: Codex
- Goal and acceptance checks: Tools → Cookie cutter opens an isolated workspace; image/AI extraction produces an editable closed outline; millimetre controls produce a validated watertight cutter; STL/SVG/design export and existing backend 3MF/slicer handoff preserve size. Verify geometry, input errors, actual React interactions, build and context audit.
- Authorized scope and exclusions: User approved implementation of proposed first silhouette-cutter version. Reuse installed segmentation and manifold WASM; no model download, generic reconstruction/CADFit redesign, stamp details, project replacement or application restart.
- Files owned / potentially shared: new `genie3d-app/src/features/cookie-cutter/`, focused tests/diagnostic and contract; narrow additions in App.tsx, DropZone.tsx, ConnectionIcon.tsx; shared task/index/state/changelog/update log appended after reread.
- Starting baseline: branch main, extensive pre-existing source/docs/untracked material and Companion work. No reset, restore, broad staging or unrelated cleanup. Overview packet attempted in preceding feasibility turn and refused at 118682 characters (24000 ceiling); selective source reads used instead. Existing context audit documented as failing for broad drift.

## Checkpoints

- Read MANDATORY, AGENTS, shared handoff/latest updates, STATE/INDEX, task skill and operations. Inspected Tools, upload/export and slicer contracts, segmentation hardware reservation/purge, model orchestration lifecycle and installed manifold API. Python Shapely absent; use existing browser manifold WASM in a disposable worker rather than introducing geometry dependencies.
- Design: AI extracts a subject with existing `/segment_sam2` (hardware reservation and explicit post-request purge); deterministic alpha/luminance mask → largest exterior contour → bounded simplification → user approval. Never claim generative line-art inference. Millimetre outline defines the cutting cavity; outward offsets create wall/edge/grip with union and solid validation. Standalone cutter state/export must not mutate active project or export options.
- Implemented workspace/menu, pixel tracing and outline validation, keyboard/pointer editor and undo, draft/design/SVG, worker-owned WASM solid, on-demand Three preview and exact-mm adapters.12focused tests PASS. Initial notch regression exposed contour-count insufficiency; added opposing exterior-wall clearance check and regression now passes.
- Browser a blocked by sandbox `spawn EPERM`; approved dedicated diagnostic prefix, b PASS with real Tools/React/worker/Three/download and five behavior groups, zero page errors. Actual BiRefNet request on synthetic opaque512pxheart returns200/engine=birefnet_general/fallback=false and becomes validated cutter. Fallback/409 preserve prior outline. Screenshots inspected; no user photos used. API healthyIDLE after completion.
- Actual production front-end GLB→live `/export/upload`→3MF PASS for heart/star/circle (100mm cavity,16mmheight); outputs at `output/verification/cookie-cutter-export-20261106-a`. Independent XML/trimesh roundtrip pending. Frontend build PASS; native release build session85798 pending, no app restart. Temporary misplaced change note under app removed and appended to root log; no lasting stray file.
- Independent XML/trimesh PASS for all3STL/3MF pairs: size within0.0001mm, matching volume, single oriented/watertight solid and Z=0grip. Inspector initially compared uncentred STL XY bounds against3MF; corrected for existing auto-level footprint centring, retaining exact dimensions/topology gates. Export diagnostic initial Node CJS package resolution corrected to installed ESM path before its first successful run.
- Browser c/d PASS extend pointer drag/edge insertion and simulated native STL/3MF save/slicer adapters, cancelled/failed export non-launch and exact project-store preservation. Final source review adds late-worker disposal guard, accurate pending/invalid draft status, effect-event lifecycle ownership and directly owned image URL/WebGL error UI. Scoped oxlint clean (0warnings/errors). The async native-discovery effect has an explained lint exception; it awaits native discovery before updating state.
- Native85798 failed sandbox Vite subprocessEPERM; approved rerun12261 PASS1m28s. Final native99857 PASS50.92s after resource/draft review, including final frontend build. Rebuilt `genie3d-app/src-tauri/target/release/app.exe`, no app/API restart. Final API healthyIDLE; diagnostic browsers/servers exited and no owned inference remains. Contract/INDEX/STATE/changelog/shared updates completed. Guardian checkpoint follows.

## Validation

- PASS: `node --test tests/cookie-cutter.test.mjs` in genie3d-app (12); `npm run build`; `node scripts/diagnostics/cookie_cutter_verify.mjs output/verification/cookie-cutter-20261106-b --real-ai` (real local model only for one synthetic-image call); `node scripts/diagnostics/cookie_cutter_export_verify.mjs output/verification/cookie-cutter-export-20261106-a`.
- Context audit FAILexit1: pre-existing broad source drift/stale generated index plus new source. No broad baseline refresh. Physical printing and native interactive slicer acceptance unrun.
- PASS: browser c/d final actual-component workflow (5behavior groups,0page errors), simulated native adapters only; `.\venv\Scripts\python.exe scripts/diagnostics/cookie_cutter_export_verify.py output/verification/cookie-cutter-export-20261106-a`; scoped oxlint; final `npx tauri build --no-bundle` (PATH includes Cargo); scoped `git diff --check`.
- Final context-check stderr/stdout retained at `output/verification/cookie-cutter-20261106-d/context-check.txt` (exit1, drift/stale index). An intermediate test subprocessEPERM reran via approved `node --test` prefix and12checks passed. No failed check is counted as passing.

## Recovery / next action

- Complete first silhouette-cutter implementation; next user action is Tools → Cookie cutter in updated development UI or rebuilt desktop after normal reopen. Inspect the preview and slicer result before actual printing. Future work: arbitrary-photo qualification and separate interior stamp design. No pending owned job/process.

## Handoff / completion

- Delivered isolated local silhouette→parametric cutter workflow with direct/AI tracing, editing, validation, draft/design/SVG/STL/3MF and installed-slicer adapters. This is not generative line-art or interior stamp generation. Active reconstruction project/data/export preferences preserved, existing extensive unrelated edits retained. No model download, installation or native/API restart. See [contract](../COOKIE_CUTTER.md) and verification artifacts above.

- Guardian checkpoint saved: refs/autosave/cookie-cutter-20261106 at d895a74388ccade3d5ebed069b9d32dfb9434a7f (full current source snapshot including existing concurrent work, private index). Initial sandbox snapshot could not create commit; approved rerun succeeded. Main/shared index retained.
