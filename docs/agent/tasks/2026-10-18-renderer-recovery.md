# 2026-10-18-renderer-recovery — recover desktop rendering and repair checkpoint reads

- Status: complete for implementation; native failure-injection acceptance outstanding
- Updated: 2026-10-18
- Owner: Codex
- Goal: replace exposed browser failure with bounded native recovery and useful diagnostics; address now-captured checkpoint storage access violation. Preserve saved generation and existing autosave; do not promise recovery of unsaved in-memory edits.
- Scope: native renderer failure handler, app-owned Hunyuan checkpoint reader, focused tests/docs. No RAM guard/paging changes, no user-process termination or speculative UI/session architecture redesign.
- Files: genie3d_api/hunyuan_memory.py, tests/test_hunyuan_memory.py; native recovery module/lib/Cargo dependency if needed. Coordinate source by re-reading before edits.
- Baseline: clean after56c7c76. Prior native-worker retry active.

## Evidence / checkpoints

- User screenshot shows WebView error Crashpad_HandlerDidNotRespond. No WebView ProcessFailed handler currently wired. UI-only error boundaries cannot handle a dead renderer.
- Latest seven-photo run a62c5321-8089-4613-99a0-ba996d1b1e87 completed all four candidates and Fusion; final result exists on disk. Prior retry worked. Printable-volume acceptance false; visual quality has not been reviewed.
- Native fault log now identifies torch/storage.py __getitem__ from hunyuan_memory.py line112, safe_open.get_tensor checkpoint mapped-storage loading. CPU thread limits did not eliminate it. Replaced PyTorch storage slicing with Python-owned copy-on-write buffer views; existing block streaming and Windows paging retained. This fixes the captured access path without asserting all native crashes impossible.
- Screenshot file timestamp19:17 precedes completion19:26: the backend continued after renderer failure. Earlier conversational inference about display-after-completion was corrected. Exact renderer cause unproven.
- Native handler covers renderer exit/unresponsiveness with bounded recovery page; browser exit/repeated recovery failure gets OS notice. Auxiliary GPU/utility/subframe events retain the live editor. Native confirmed close avoids dead React save/close dependency; react-loaded milestone resets failure state. Reopening is user initiated and does not claim unsaved in-memory edits survive.

## Validation / next action

- PASS22 Rust library tests,1 existing ignored via cargo test --offline --lib. PASS2 checkpoint buffer/streaming tests. Revised loader real load/encoding/first-step diagnostic exit0; output/verification/checkpoint-views-20261018-a. Stops after one step; no full new generation or exact native bug stress acceptance.
- Existing native development watcher automatically rebuilt/reopened as source changed. No explicit task-owned app termination. Backend health ok/IDLE after initial watcher rebuild. No forced live renderer crash; actual ProcessFailed UI behavior remains for interactive acceptance.
- PASS26 Python tests: venv/Scripts/python.exe -m unittest tests.test_hunyuan_memory tests.test_isolated_worker tests.test_fusion_integration. PASS context265 and diff whitespace checks after reviewed architecture/operations updates and baseline refresh.
- Final saved GLB independently reopens via trimesh with120453 vertices/241030 faces. This verifies readable saved geometry, not visual or printable acceptance.
- Native watcher rebuilt current development app12208; backend health ok/IDLE. No owned diagnostic/model worker remains. Packaged release not rebuilt. Source/docs checkpoint via Git Guardian.

## Recovery / next action

- Next failure should produce native ProcessFailed diagnostic and the bounded recovery page; actual failure injection remains for a controlled standalone app session, not an unsaved user project. Renderer allocation/crash cause remains unproven; do not claim this fallback prevents all renderer failures.
- If checkpoint access violation recurs, inspect new native fault stack and mapping ownership before changes. No RAM cutoffs, limits, model precision/quality or paging-policy changes were introduced.
- Saved user result: output/a62c5321-8089-4613-99a0-ba996d1b1e87.reconstruction/result.glb. Existing autosave mechanism is retained; no claim that every unsaved edit survives renderer death.
