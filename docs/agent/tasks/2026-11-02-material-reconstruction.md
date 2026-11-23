# 2026-11-02-material-reconstruction — Reference-driven editable PBR reconstruction

- Status: implemented — panda functional qualification complete; reference-quality acceptance pending
- Updated: 2026-11-02
- Owner: Codex
- Goal and acceptance checks: implement the approved reconstruction plan; recover panda markings and depicted clay appearance, camera/depth-correct observations, editable regions, preserved surface geometry, bounded local inference on this machine and resource-based scheduling on stronger hardware. Structural completion alone is not visual acceptance.
- Authorized scope and exclusions: materials providers/runtime, saved-mesh reconstruction/revision jobs, related generation/API/project/viewer/settings integration, focused tests/diagnostics/docs. No unrelated cleanup, geometry redesign, user-process termination, Windows reboot, cloud uploads or hardcoded panda/GPU-model rules.
- Files owned / potentially shared: new materials reconstruction modules and tests; narrow edits to materials/__init__.py/base.py, gen_runner.py, server.py, project persistence and frontend material controls/viewport. Re-read shared files before edits.
- Starting baseline: main; extensive pre-existing dirty/untracked materials, frontend/backend and docs retained. Previous investigation read mandatory rules/handoff/state/index/workflow; overview packet exceeds size ceiling, context check has broad pre-existing fingerprint/index drift.

## Checkpoints

- Approved plan and preferences retained: detailed reference-matching surfaces, optional correction, automatic resource-based local scheduling, must work on current 8 GB/16 GB machine; stronger hardware improves capacity. UVs remain storage; faulty prior appearance must not seed reconstruction. Source geometry stays recoverable.
- Candidate saved panda artifacts: output/97f060b5.glb and output/97f060b5_input.png (Nov 2). Identity/geometry and source hashes must be verified before a material-only trial. No inference or restart started.

## Validation

- Prior investigation: static source verifies bounding-box projection, abs-normal observation, mirrored-back propagation, class median colors/retained old atlas; clay/porcelain mapped to Unknown.
- Not yet run: implementation checks, real reconstruction and visual acceptance.

## Recovery / next action

Inspect saved panda and original checkpoint, runtime/artifact availability, projection/paint interfaces, API job/persistence ownership. Implement and verify isolated observation/baking contracts before model integration. Record owned processes and failures at each checkpoint.

## Handoff / completion

Implementation delivered with the real saved panda and repeatable checks below. No claim of exact reference materials, arbitrary-object qualification or accepted inferred-side quality.

### Resumed checkpoint — Codex, November 2
- User resumed after pause. No scheduled continuation was created before the interruption. Backend28812 remains IDLE; desktop28004 retained, no owned inference active. Revalidate ownership before any refresh.
- Native fresh paint-o completes six views with unchanged FP16 weights/resolution: allocatedCUDA4.12GiB, reserved6.23GiB, peak workerRSS6.69GiB. Earlier full-i retains correct color/complete coverage but exposed UV seam shading; smooth-normal preservation and verified legacy checkpoint recovery are implemented, final visual qualification pending.
- 47 focused backend checks previously passed; new recovery/region reassignment behavior and final live API/browser/export checks remain. Current scope stays material reconstruction only. Next test those behaviors, refresh only verified idle API, then run fresh full reconstruction and inspect relighting/export. Existing original panda and all failed diagnostic evidence retained.

### Implementation checkpoint
- Added calibrated observation/raster/bake contracts; pinned SuperMat mmap/meta isolated worker and provisioner; clean Hunyuan multiview-only proposal worker, bounded-area exact UV charts and compiled native-equivalent gap continuation. Two-model native paint exceeded comfortable RAM, so diagnostic a was stopped; b hit original unwrap120s; dense bounded-chart unwrapc now53s/all694352triangles. Diagnosticd yielded on repeated health timeouts; e stopped to replace Python vertex loops; f produced a full generated proposal, but g visual inspection identified byte-range inversion in the new renderer adapter. That defect is fixed; f/g remain failed visual evidence, not accepted assets.
- Real reference estimation succeeds (peak4.12GB CUDA allocated/4.38GB reserved, first8.09s). Foreground metallic quantiles0.012/0.039/0.149; roughness0.451/0.506/0.553. Source-only projection visually restores panda patches/mouth/limbs/hat; camera IoU0.953. Fullg uses explicit saved generated proposal and reports31.2%observed/65.5%inferred/3.3%uncovered before the gap fix. Native SAM2tiny runs9masks.
- New material-only API jobs/inspection/revision/alignment, portable GLB region metadata and masks, property/reference/surface-geodesic edits, immutable base-map revisions, original checkpoint preservation; Semantic Materials now dispatches reconstruction. Combined old flags share PBR; legacy implementations remain explicit test fixtures. Fusion camera/crop/canonical-frame observation adapter added, integration in progress. Generation avoids duplicate old paint.
- Material editor connected to viewport: reconstruction, comparison, editable properties, reference brushing, surface strokes, manual camera preview, history and keep-version. Frontend builds PASS; actual React browser fixture PASS for properties/masks/surface stroke submission/comparison/history/alignment/narrow/keep, screenshots inspected. Backend26focused checks PASS; new brush/upload/composite-flags and compiled traversal checks pass separately.
- Active diagnostic47270: paint-h replays actual saved native views with fixed normalization and bounded chart-only inpainting. No app/backend restart or user process termination. Next inspect h, run complete corrected reconstruction and GLB/export/property/relighting/worker cleanup checks; finish API/browser tests and durable docs/snapshot.

### Live qualification checkpoint
- Codex:49focused backend checks run; initial new reassignment test fixture omitted required geometry hash, corrected and all21reconstruction tests now PASS (other28passed). Frontend production build and12targeted tests PASS; actual editor/settings fixtures c/b PASS. Test harness cwd mistake retained as failed b; no app failure implied.
- Backend-only idle refresh succeeded: API13472/launcher28612 retained desktop28004. New routes exposed. Real editor/live API job034e46eb-c56f-441a-a194-431e9933cf23 now owns hardware under output/*-materials; model work active, do not restart or dispatch competing inference. Source bad panda supplied plus validated original checkpoint normals. Auto2048; camera fitting finished. Next wait, inspect exported actual Three relighting and round-trip.

### Resource ownership correction — Codex
- Live-a stopped at unchanged768MiB RAM reserve during estimator CPU offload; all workers released and original retained. Live-b was deliberately cancelled before inference to repair that ownership path, not accepted as a run.
- New stage-specific resident choices use live freeVRAM (6656MiB envelope), independent of GPU name. SuperMat weights are indexed without resident storage in main Torch, then strict keys/shapes and verified original FP32 bytes stream directly to CUDA in16MiB chunks. Resident-p without direct streaming peaked5.61GiB treeRSS/min0.65GiB free; direct-q peaks3.44GiB/min4.04GiB free, and both albedo+ORM PNG hashes are identical. No model math/precision/resolution or reserve change.
- Native paint now can load its original FP16 weights directly to CUDA under the same stage-specific choice, retaining CPU offload on lower freeVRAM.49backendchecks PASS after changes. Fresh real editor/API live-c jobc3b9d936-a74d-477a-ae71-457b50c53dc1 active (session35771), no replay. Next wait/inspect/export; do not run competing models.

### Real saved result and export checkpoint — Codex
- Fresh API jobc3b9d936-a74d-477a-ae71-457b50c53dc1 COMPLETED in480.30s (no replay). Native views/SuperMat/SAM2tiny9masks,2048atlas,93editable regions,31.21percent observed/68.79inferred/zero uncovered;694352originaltriangles retained. Actual Three neutral/warm/cool and three side/back renders +39MBGLTFExporter PASS in material-asset-b. Visual: markings restored; inferred surfaces show texture flecks and geometry gloss, remain proposal not exact reference proof.
- Real roundtripc PASS: unchanged triangles, maximum supplied-normal error4.84e-8, portable masks/properties/revision survive both rawGLB andactualThree export. Initial verifier caught Scene.to_mesh losing supplied normals and node extras; load_surface now explicitly preserves/transforms normals and recovers metadata from node hierarchy. Regression added.
- Live-c browser harness observed actual reconstruction and completed real revisiond7aa0172, but its Playwright receipt observer threw inspector-cache eviction; script failed before final history/keep. Fixed receipts inside browser Fetch cloning, revision-only mode added to finish that boundary without rerunning models. No final harness pass claimed yet.
- Native resident c peakCUDAallocated7.34GiB/reserved10.01GiB (WDDM reservation exceedsphysical8GiB). Current paint-r diagnostic(session88228) tests exact original FP16 per-block streaming on limited freeVRAM instead; originalUVcheckpoint reused, views freshly generated. Do not dispatch live/API model work while r active. Next compare exact view bytes, finish actual revision/history/keep and final docs/snapshot.

### Delivery checkpoint — Codex
- Final saved automatic proposal: output/c3b9d936-a74d-477a-ae71-457b50c53dc1.glb; neutral/warm/cool/right/back/left actual renders in material-asset-20261102-b. Original97f060b5GLB bytes match uploaded input; source images remain local. It restores panda markings, but inferred texture flecks/geometry gloss remain and exact reference acceptance is not claimed.
- Final limited-device native paint-r PASS: fresh model views byte-identical6/6 to resident c; native atlas identicalUV, mean byte delta0.000017 with2.07e-6channels differing by>1 due bake accumulation. AllocatedCUDA3.91GiB/reserved6.50GiB; peak workerRSS3.26GiB, minimumfree3.69GiB. OriginalFP16weights/math/native512 retained, block streaming below10.5GiB freeVRAM; stronger-device residency remains resource-based. SuperMat direct-q identicalPNGmaps, nativeFP32,3.44GiB treeRSS.
- Actual full Viewport3D -> Materials -> source-frame snapshot -> live inspect/revise -> undo/redo -> keep new version PASS in material-live-20261102-h (revisionc97f48fc). Scene flattening preserves normals, Three node extras retain masks, and viewer normalization is excluded from portableGLB/material snapshots. Actual viewport-export+kept revision roundtrip-e PASS:694352triangles, maxnormalerror5.50e-8, masks/property revisions valid. Harness d startup race/e-f exact-label selector/gFetch-ok typo failures retained; they did not overwrite user assets.
- Final verification:50focused backendchecks PASS;4checkpointCPU/CUDA checks PASS;12frontend checks PASS; frontend production build PASS; isolated editor d/settings b PASS; realThree asset b androundtrips c/d/e PASS. Final context check exit1 for broad pre-existing plus current source/index drift, report in live-h; no broad fingerprint refresh. Native packaged release build/physical desktop interaction/arbitrary-object or strongerhardware qualification not run.
- Final live API28700/launcher15752 IDLE, desktop28004 retained, zero API worker descendants. No model/download owned worker remains. No user project automatically replaced. Next action is review the automatic proposal (69percent inferred); quality follow-up should focus inferred flecks/interior image-to-geometry alignment without geometry redesign. No scheduled continuation was created. Safety snapshot follows this checkpoint.

- Independent source safety checkpoint created successfully:56361a04cb71fb26ebfb33e191aad96aefe9d4c6 at refs/autosave/material-reconstruction-20261102 (private index; main/staging unchanged).
