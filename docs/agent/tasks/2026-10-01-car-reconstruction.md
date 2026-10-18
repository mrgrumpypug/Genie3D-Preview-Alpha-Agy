# Car reconstruction failure
- Status: fusion repaired and captured car input GPU-verified; native backend refresh pending
- Owner: /root
- Scope: DA3 multi-photo input/fusion and validation; preserve single-image Hunyuan and unrelated Link work.
- Evidence: latest four-photo diagnostics report DA3-BASE, 3.01 s, 46843 vertices/97450 faces and watertight. Current mesher voxelizes sparse surface samples and keeps largest component; no geometric fidelity validation. Viewport model label is hardcoded Hunyuan3D-2.
- Goal: reproduce from saved car inputs, correct geometry fusion or fail clearly rather than return shredded mesh. No replacement-model download or architecture expansion.
- Next: inspect saved input dimensions/dependencies and run bounded diagnostics in workspace output. Record limitations explicitly.


## Checkpoint
- Actual saved four-photo mesh read without modification: one connected watertight component, Euler -1882, therefore 942 handles. Earlier commentary estimated 943; measured arithmetic corrected here.
- Added conservative topology and fragment-retention rejection. Actual failed mesh now raises validation error with 942 handles. Not a reconstruction-fusion fix.
- Original volume lattice test revealed it previously accepted a small disconnected fragment. It now asserts failure; clean sphere and high-genus fixture exercise the sanity gate. All four focused Python tests pass.
- Corrected new-job DA3 model provenance and removed hardcoded Hunyuan label. Existing saved meshes without provenance show generic Genie 3D.
- Requested original photo paths asynchronously. Temporary photo inputs no longer exist. No GPU job started (free system RAM ~2.9 GiB at inspection); no models downloaded or user outputs changed.
- Next: obtain original photo paths, reproduce camera/depth outputs, replace point-occupancy extraction with validated camera-aware surface fusion within adapter scope. Do not treat current task as quality fixed.
- Logical checkpoint ready for Git Guardian; unrelated phone-link work preserved.

- Final checks: frontend build PASS; 8 submission tests PASS; 4 geometry tests PASS; context check PASS (188 fingerprints). Actual failed user GLB rejected as expected. No active tool processes remain.

## Error-message follow-up
- Log confirms repeated failures from disconnected-depth-fragment gate. Generic error_formatter discarded the actionable message. Returning to multi-photo review remounts selection and reruns segmentation.
- Scope: typed user-facing reconstruction errors and restore already prepared source/cutout pairs on failure. Geometry fusion remains incomplete.

- Follow-up implemented: typed ReconstructionQualityError preserves safe actionable rejection text through worker formatting. Unexpected errors remain generic. Multi-photo submission now retains source/cutout pairs and restores previews without repeat inference after failure; pending upload flag is cleared.
- Follow-up validation: six Python geometry/error tests PASS; eight frontend submission tests PASS; TypeScript/Vite build PASS. Native failure/review UI not runtime exercised. Underlying fusion repair still awaits original photo paths.

## Staged-phone-input preservation
- User explicitly restaged photos and authorized diagnostic preservation. Phone bridge retains claimed files only in renderer memory. Temporarily instrument existing preview effect (no new hooks, to preserve HMR state) to write staged originals through existing native atomic_write_file into ignored workspace diagnostic output. Remove instrumentation immediately after preservation.
- Preservation attempt produced no files; temporary instrumentation removed. Native window inspection was blocked by a Computer Use app approval timeout. App was not restarted or refreshed. Next: obtain app inspection access and preserve staged inputs before reproducing fusion.
- 2026-10-02: user enabled app access and manually resolved DevTools paste protection. Preserved four original JPEG files and four existing RGBA cutouts via the existing native atomic write command in ignored `output/verification/car-inputs-20261001/`. Verified all eight images decode at 2400 x 1800; local manifest records byte sizes and SHA-256. No app restart, refresh, selection rerun, or generation. Temporary renderer reference removed and DevTools closed. Next: reproduce DA3 camera/depth predictions from these captured inputs and repair fusion; inputs are no longer a blocker.

## Fusion repair in progress
- Objective: use original RGB photos for DA3 camera/depth estimation while retaining reviewed RGBA alpha masks for object-only fusion; replace occupied-point marching cubes with projective signed-distance fusion driven by DA3 intrinsics/extrinsics.
- Allowed files: `App.tsx`, `/reconstruct` upload handling, DA3 job plumbing/adapter, focused tests and maintained task/architecture/changelog notes. Preserve single-image Hunyuan and unrelated GenieLink work.
- Acceptance: multipart contract keeps each source paired with its reviewed mask; synthetic calibrated views extract one coherent watertight volume without high-genus point shells; actual captured car set is run when host RAM makes GPU loading safe; failures remain explicit.
- Current constraint: only 0.71 GiB host RAM available at inspection, so an overlapping DA3 process is unsafe. No model run or download started. Next: implement the bounded data-path and CPU fusion tests, then recheck memory for the real four-photo run.

## Fusion repair checkpoint
- Frontend submits paired `source_images` and reviewed-mask `images`; FastAPI validates the count, bounds/saves each pair separately, and the generation job cleans both temporary sets. Legacy clients fall back to cutout input.
- DA3 now estimates cameras/depth from original RGB scene detail. Reviewed alpha masks constrain projective camera-space signed distances; silhouette carving and robust confident depth constraints replace sparse surface-point occupancy. Fusion resolution is bounded to 64–192 for host memory, with resolution-scaled smoothing.
- Calibrated six-camera sphere fixture: one connected watertight volume, Euler 2 / zero handles. Focused Python suites: 15 PASS. Frontend submission suite: 8 PASS. TypeScript/Vite production build: PASS. Python compile: PASS.
- Actual preserved four-photo car at requested 192: 81,317 vertices, 162,630 faces, one component, watertight, Euler 2 / zero handles, 9.26 s. Peak allocated VRAM 1,692.6 MiB; post-release 16.3 MiB; peak process RAM 2,242.8 MiB. PCA extents 2.465 × 1.130 × 1.073 show a coherent long vehicle volume. Output retained under ignored `output/verification/car-tsdf-192-smoothed.glb` for local review.
- Next: refresh the supervised backend so the open native app loads the new Python path, then run final native submission/status/download acceptance. Do not modify unrelated GenieLink work.
