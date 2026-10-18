# Live Fusion donor selection and improvement

- Owner: Codex /root
- Status: implemented and live backend tested; visual user acceptance pending
- Objective: make the preferred-base comparison usable in the hot application, improve coherent donor transfers, retain recoverable versions. CADFit stays optional and unavailable until a useful fitted result exists; licensing is delegated to another agent.
- Scope: Fusion region processing, candidate selection/re-fusion API and viewport controls, focused validation and live deployment. Preserve unrelated viewport/project/library work.
- Baseline: Guardian `9c3857501af07630667e5feceab611bf92b33eb3`, `refs/autosave/fusion-live-before`.
- Findings: previous selective result uses explicit preferred source; the application has no control that sets it. Default whole-mesh scoring can therefore retain a different base. Current viewport lighting was fixed by another task and must stay intact. Cached comparison has one closed component; larger topology-changing assembly is unfinished.
- Verification: pending. Overview packet exceeds its limit; relevant source/docs read directly.
- Next: expose saved candidate choice and re-fusion, improve regional transfer, run focused checks and deploy to the observed live development instance. Do not claim existing saved meshes change automatically.


## Delivered

- Hot Vite UI now serves a candidate preview dialog and `Choose base & fuse`. The selected original Hunyuan candidate is previewed; re-fusion uses its registered world-space version. The new result follows the existing job/progress/version-history flow. Photo texture rebaking is explicit and off by default for fast geometry review. No unsupported CADFit toggle was added.
- Added immutable cached re-fusion worker and API route, registered with the disposable worker allowlist and existing job locking/cancellation. Sources, masks, evidence, prior seeds/revisions and transformations remain preserved; new code fingerprints and parent identity are recorded. Re-fusion cannot overwrite an old output.
- `symbiosis-selective-v2` uses local edge/face distortion limiting and withdraws locally conflicting transfers rather than rejecting all other regions. Larger bounded donor displacements now survive while preserving original connectivity. This is still constrained projection, not completed topology-changing part replacement.
- Found the actual mismatch: latest live van reconstruction had no preferred source set. Its second saved candidate uses the same source identity as the preferred historical comparison. The chooser labels it Candidate 2 (one-based UI); no universal second-candidate rule exists.

## Verification and deployment

- Seven focused Fusion tests pass. Frontend TypeScript/Vite production build passes (existing bundle-size/manifold warnings). React review applied: explicit pending/errors, abortable metadata fetch, keyboard Escape, immutable history; native pointer interaction has not been automated.
- Refreshed only the verified IDLE desktop-owned Python backend via supervisor recovery; kept the desktop process and project open. Confirmed live OpenAPI exposes `/reconstruction/{identity}/fuse`; Vite serves new chooser code.
- Actual live API job `4cfb2b79-0ae2-49e4-be8f-03b7a064bc3d` completed on the latest five-photo van using four cached candidates: 9.21 s, 33,358 vertices / 66,724 faces, one closed oriented component after GLB reload. Ownership counts: base 31,763, donors 409 / 692 / 494. Sampled RSS peak 632,143,872 bytes; minimum available system RAM 855,822,336 bytes. Geometry-only output and separate printable derivative succeeded; this was not new model inference.
- Historical four-photo smoke: one closed component / 68,168 faces; objective .1858717 to .1850159, 644 donor vertices. Earlier larger-motion attempt was rejected and retained for inspection. Numeric improvement is not proof of photorealistic geometry.
- A direct textured smoke failed at Windows sandbox temporary-file permissions, after geometry/print export. This texture path is not marked passing. User-requested photo rebaking remains optional and uses the existing baker. Diagnostic renderer fixed to accept neutral materials without UVs and identify neutral fill honestly.
- Acceptance artifacts: `output/verification/fusion-live-acceptance.json`, `fusion-live-job.json`, `fusion-live-result.png`. The API smoke result was not silently inserted into the user's active viewport; the deployed chooser starts the same workflow and records a new project version.

## Remaining

## Follow-up: failed submission

- User reported `Failed to fetch` from the live candidate chooser. Reproduced POST with browser Origin: HTTP 500, `NameError: get_orchestrator is not defined`. The last-added busy guard omitted its local import; previous end-to-end verification preceded that guard. Error lacked CORS headers, masking the server error in the browser.
- Scope: add missing import, refresh verified idle owned backend, verify invalid selection and real candidate submission after the final change. No unrelated cleanup.

Native click-through and user visual acceptance; genuinely larger coherent part/topology transfers, higher-resolution GPU generation, and CADFit stage resume/final fit. CADFit remains unaccepted after the prior bounded timeout. Licensing stays with the other agent. Do not claim this slice completes the full Fusion architecture.


- Additional end-to-end failure exposed upload cleanup deleting borrowed saved source photos. Cached jobs now skip temporary-input deletion. Preserved the affected reconstruction under `output/recovery/fusion-source-cleanup-20261008`, then restored only five missing photographs from the intact completed refinement after checking their saved pixel identities. Existing files were not overwritten.
- Focused `test_fusion_input_ownership.py` passes: failure preserves cached photos while deleting ordinary upload inputs. Live invalid-candidate request now returns HTTP 422 with CORS; a valid Candidate 3 request returns HTTP 200 with CORS. Final completion and post-cleanup source-integrity check pending below.
`n- Final live verification passed after both fixes: Candidate 3 job completed, GLB download HTTP 200 (1,782,732 bytes), and all five original source identities remained intact after cleanup. Context check PASS (214 fingerprints).
