# Fusion symbiosis first working slice

- Status: active — first implementation slice checkpointed; seam refinement and user acceptance remain
- Owner: Codex /root
- Updated: 2026-10-08
- Goal: implement complementary 2.1 candidate collection and regional, higher-resolution surface fusion in the existing reconstruction path. User authorized Start; follow [sprint contract](../FUSION_SYMBIOSIS_SPRINT.md).
- Scope: Fusion backend, focused regression checks, cached real-input smoke, maintained docs. No 2mv, dependency swaps, broad benchmark campaigns or unrelated UI cleanup.
- Files: `genie3d_api/fusion_engine.py`, new regional fusion module, alignment scoring, focused tests and diagnostic script; documentation and source fingerprints.
- Baseline: branch `recovery/test-tree-candidate-3`; Guardian snapshot `ba93b5523518fd266eed73ce5af421018e97700c` at `refs/autosave/fusion-symbiosis-implementation-before`. Existing application/library changes remain untouched.

## Decisions and checkpoints

- Existing code generates two largest-mask candidates, picks one entire mesh and caps voxel fusion at 192. Replace that default path with complementary-view candidates, local candidate depth selection and bounded high-resolution projective fusion. Preserve candidates/selection artifacts and old functions for comparison.
- Use disposable workers already in place; model loading/unloading remains unchanged. Rendering/geometry fusion runs on CPU after workers exit.
- Keep checks focused and user visual acceptance separate from numerical diagnostics.
- Implemented four-view direction/area selection, stable source-derived seeds, per-candidate alignment artifacts, local depth ownership and default engine routing. Raised alignment scoring to 128 and final diagnostics to 256; stitching requests 384–512 while DA3/Hunyuan inference stays 504/512.
- First camera-projective stitch failed real-input validation (numerical collapsed triangles). Visibility/interpolation correction still yielded 501 components and visibly noisy geometry. Those diagnostic outputs are rejected, not quality improvements. Replaced that approach with candidate triangle-distance fields and ownership anchored on mesh faces; DA3 supplies selection constraints and bounded supported corrections.
- Current extraction uses bounded uniform-grid marching cubes, eight triangle-centroid neighbors for approximate distance with interpolated pseudonormals, four-voxel seam connectors and narrow numerical welding. Adaptive topology and broad shape acceptance remain future work.
- Preserved the prior candidates rather than deleting fragments. New separate components trigger a user-visible warning and withhold printable output. Raw mesh closure now participates in surface validation: component splitting can repair tiny boundaries, so its component-level volume result alone was misleading for the exported raw mesh.

## Validation

- `venv/Scripts/python.exe tests/test_fusion_regions.py`: 5 passed. Covers regional selection, duplicate/invalid view exclusion, closed finite extraction/cancellation, and four-candidate engine routing with mocked model workers. Windows temporary-directory sandbox access failed first; the same checks passed outside sandbox. No weights loaded.
- Final focused regional checks: 5 passed in 5.167 seconds after seam implementation. Syntax compile passed; subsequent raw-closure reporting correction exercised by loading the real exported result and regenerating its report.
- Cached real-input smoke: `venv/Scripts/python.exe scripts/diagnostics/fusion_regions_smoke.py --state output/verification/b344b6a9-636a-4018-b682-a817ff258ad6.reconstruction/state.json --output output/verification/fusion-symbiosis-20261008-seams --resolution 384`. 100.05 seconds, 464,778 vertices / 929,655 faces, sampled peak process-tree RSS 913,944,576 bytes, minimum available RAM 5,313,892,352 bytes. Device-wide usage 303 MiB includes other apps; this was CPU-only cached geometry, not model inference.
- Ownership on anchor faces: 65,260 completion candidate, 8,703 second candidate, 2,355 supported DA3 correction. Candidate agreement is not independent photographic support. Aggregate depth/silhouette objective 0.143952 -> 0.133588; not proof of visual improvement or per-view release acceptance.
- Remaining real artifact defects: 40 components, raw mesh not watertight, front/seam roughness still visible. Geometry is an experimental rendering proposal, **not print-ready or professionally validated**. Earlier 501/352-component outputs were superseded. No fragment deletion or symmetry applied.
- Review artifacts: `output/verification/fusion-symbiosis-20261008-seams/result.glb`, `candidate-0.glb`, `candidate-1.glb`, fixed-camera `comparison.png`, per-view ownership maps and `report.json`. These are generated local outputs, not checked-in private photo data.
- No fresh four-candidate GPU inference, native-app restart, texture rerun, broad benchmark or full test suite performed, per the build-first contract. Existing cached priors used low extraction resolution; the smoke does not demonstrate the full benefit of new high-resolution 2.1 candidates.

## Next action

First slice is routed through the existing reconstruction job. Inspect the fixed-camera comparison with the user, then address residual patch seams/fragmentation and exercise fresh complementary 2.1 candidates at the desired extraction resolution. Do not confuse high-resolution stitching with higher learned input resolution. Keep the prior candidates and failed proposals recoverable. Backend source takes effect on the next normal backend restart; no running app was stopped or relaunched. No owned model/smoke worker remains running.

## Documentation and recovery

Updated sprint/state/maintained plan/operations/changelog and reviewed source fingerprint changes. Final `python scripts/agent_context.py check` passed with 210 fingerprints, generated index, document links and entry budget; focused diff whitespace check passed. Guardian completion checkpoint target: `refs/autosave/fusion-symbiosis-first-slice`. This checkpoint is not completion of the whole weekly sprint.
