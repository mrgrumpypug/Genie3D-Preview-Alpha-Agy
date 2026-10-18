# Automatic photographic reconstruction core

## Latest resume checkpoint — October 13, 23:31 local

The core is unfinished. Normal UX remains photos → Generate → one automatic result; internal source inspection is optional. No object/class/source-index recipe, contribution quota, quality downgrade, new normalized hull or production default switch was introduced. Current user model/cache is preserved. CADFit and semantic procedural Blender/USD materials remain downstream.

- **Implemented this continuation:** hash-verified cached join replay; floor-consistent ownership with transition exclusion; compact geodesic source regions; foreground-first SIFT budgeting; independent camera audit with held-out depth/image/planar checks; exact faster collar/zipper costs; explicit source-generator release; immutable face/center views avoiding repeated Trimesh hashing; separate immutable camera-correction experiment.
- **Verified:** final 73 combined tests PASS in85.316s (`test_fusion_automatic`, `test_fusion_patch_join`, `test_fusion_decision`, `test_da3_reconstruction`, `test_isolated_worker`, `test_fusion_camera_audit`, `test_fusion_photo_detail`). Synthetic four/twenty-view fixtures are not real diverse-object/hardware acceptance. Exact collar predicate benchmark100k points/512segments:9.785s→0.144s, identical decisions.
- **Real geometry:** `output/verification/join-replay-20261013-f/replay-report.json` completes at actual1.42GiB admission, all5 photo checks pass, but0 compatible preserved cores/56components. Rejected; no activation. Earlier c timed out; d/e were intentionally cancelled diagnostic workers after verified ownership, not Genie.
- **Camera evidence:** rear1/4 image-only pose passes42 held-out tracks,p95 reprojection0.762px,p95 maximum source/target depth disagreement4.339%. It also fits153 independently matched2048 rear tracks,p95 epipolar1.051px. Other views remain inconsistent, so this is not global calibration. `output/verification/camera-pose-20261013-a/` records exact matrices/input hashes/cross-view failures.
- **Corrected trial:** `output/verification/camera-corrected-20261013-a/` verifies original evidence/input hashes, applies only supported independent hypotheses in NEW files, recomputes support and transforms the corresponding conditioned surface by `inverse(Enew) @ Eold`. Pixels/z-depth and shape are preserved (actual rotation error1.22e-7). At saved256 resolution, three fields finish; unchanged768MiB guard stops field4 before joining. `report.json` is resource_blocked, accepted/live_promotedFalse. There is no durable field-completion manifest; do not blindly reuse partial fields.
- **Runtime:** all owned diagnostics have exited. Native Genie34316 remains open; HTTP health statusok/lifecycleIDLE. DevVite1420 was absent. Manual-close answer pending after automatic review rejected forced Genie-tree restart as blockedbypolicy. Do not bypass that rejection; owned diagnostic cancellations are separate. Temporary earlier renderer page eviction was not a memory fix.

Next bounded slice:
1. Obtain sustained actual headroom for full corrected-camera validation; no reserve/quality reduction or forced-app restart workaround. Restore/verify Vite before debug reopen after a manual close.
2. Add completion/integrity journals for automatic fields so interruption does not require recomputing completed stages; reject changed geometry/evidence/resolution/code keys and incomplete buffers. Preserve camera-corrected-a artifacts before any recovery. Current diagnostic inputs are immutable; field reuse is not implemented.
3. Validate a connected foreground camera/track graph with held-out evidence, including repeated/planar/reflected-feature rejection. The rear-pair correction alone is insufficient. If cameras change, record exact corresponding source transforms and invalidate old fields/scaffold.
4. Complete raw-frame original-region joining and every-view/topology/detail validation; inspect actual saved model before production activation. Do not call the clean fallback or voxel scaffold completed Fusion. Then deliver CADFit/material layers.

Older chronological notes below are historical checkpoints, not current run status.

- Owner: Codex /root
- Status: active
- User goal: photos in, one reconstructed object out automatically. Multiple generative surfaces are internal hypotheses; inspection optional, no base chooser or contribution quotas in normal flow.
- Current steering: core assembly first; CADFit and semantic/procedural Blender/USD materials downstream. Earlier candidate recovery is emergency salvage, not successful multiview reconstruction.
- Starting branch: recovery/test-tree-candidate-3, mixed shared edits. Latest deadline recovery snapshot 1c0ae7fe1aa1056b5f336f879d44ec4036cdddbb; new Guardian snapshot requested before changes.
- Scope: versioned automatic region assembler, normal/cached dispatch and promotion gates, Advanced-only inspection, focused generic tests, one cached-car comparison and honest deployment.
- Preserve: user assets/settings, Hunyuan2.1 sequential worker lifecycle and SSD buffers, restored preview/log bounds, controlled proposal assets, rejection protection, photographic frame and RAM guards.
- Exclusions: model downloads, Hunyuan2mv, whole-surface normal pulling, blind pooled Poisson, normalizing a second hull, forced class/index/percentage ownership, pretend CADFit/material recognition, user images sent remotely.

## Implementation plan

1. Raw DA3 depth/camera/mask evidence is the geometric registration/validation frame. Use robust object bounds and photo costs, never standalone mesher normalization. Absolute scale remains uncalibrated without reference. DA3 depth integration is not a claim that a trained Gaussian splat scene exists.
2. Automatic symmetric regional assembly: stable source-identity order, distinct-photo support, coherent spatial ownership costs using photographic fit and boundary compatibility. No first-source topology privilege. Build source distance/photo-cost fields one mesh at a time on SSD; retain bounded tiles/coarse ownership arrays, not all meshes/fields or a full RAM grid.
3. Assemble the selected fields only near region joins. Reinsert compatible original-triangle region cores into the scaffold using the restricted zipper; source interior preservation recorded per face. Inferred closure labelled separately. Reject unsupported/folded/incompatible replacement without relaxing gates. Uniform scaffold extraction alone is not accepted as source-preserving final assembly.
4. Automatic promotion requires closed consistent topology where appropriate, real preserved contributions from at least two sources, per-view non-regression, stable/no excessive joins and preservation diagnostics. Visual review remains pending until inspected; do not fabricate passed visual review. Failed reconstruction remains explicit and cannot replace a valid saved model. The clean fallback stays clearly distinguished from completed multiview reconstruction.
5. Normal drag/drop generation invokes the new versioned assembly automatically only after its acceptance checks. Intermediate picker/recovery controls move behind Advanced inspection. Cached assembly does not require preferred source; old explicit selection is advanced compatibility only.

## Tests / acceptance

- Complementary distinct features from different sources survive with unchanged source cores and bounded joins.
- Ordering and duplicate copies cannot change source support/ownership. Test source IDs, not mesh numbering.
- Synthetic 4/20-camera sets and differently shaped fixtures; distinguish these from real GPU/model acceptance. No claim all object classes or real 20-photo hardware acceptance pass from synthetic tests.
- Coordinate-frame regression: input raw-world bounds/transforms preserved before canonical export.
- Cancellation/resource guard and no silent resolution reduction; cached input preserved. Automatic rejection/promotion integrates without requiring user choice.
- Actual saved-car run with original/proposal identical render frame, feature/seam inspection and per-view evidence; fresh outputs only. If rejected/resource blocked, record exact reason and keep task incomplete rather than claiming core repaired.

## Recovery / next action

Read shared updates and current files before changes. Implement streaming field/ownership core, then generic fixtures before the actual cached dataset. Checkpoint each coherent step and before long runs. No outstanding diagnostic process at start.

## Synthetic milestone / real run
- PASS: 14 automatic+patch tests, 49.432s. Exact source triangles, complementary bulges, permutation/duplicates, 4-view box and20-view sphere. No class-specific production branches. Photo non-regression uses per-view best original fit with capped measured extraction-pitch uncertainty.
- PASS: frontend build after Advanced inspection/recovery wording; normal photos generation does not require selection. Production assembler still seamless pending real acceptance.
- Collar: bounded constrained triangulation supports concave boundary segments the ordered zipper cannot join. Exact boundary edges, convex diagonal flips for 3D slivers, existing intersection/winding/closed-topology gates; originals remain fixed.
- Real cached car running: output/verification/automatic-car-20261013-a, resolution256 (saved settings), shell79292, isolated child timeout900s. Available RAM4617MiB before launch, guard768MiB unchanged. Next inspect actual photographic/visual result before activation; no GPU generation.

## Current checkpoint after performance correction
- Real trial a: cancelled owned geometry child14780, parent returned error and child exit verified. Full-volume querying reached only ~15% of field0; partial buffers/report retained, no result promoted.
- Replaced expensive empty-space fine queries with a coarse signed field plus conservative near-surface band (8fine cells + coarse-cell diagonal + triangle-radius bound). Fine extraction resolution remains256; all zero-crossing/transition neighborhoods use fine triangle queries. No RAM guard change.
- PASS:20 core/seam/decision tests46.010s after band change. PASS:27 backend ownership/routes/buffers/worker tests17.636s and18 frontend tests. Existing FastAPI deprecation/build bundle warnings remain.
- Automatic promotion policy is restricted to revision automatic-original-regions-v1 plus complete measured original/seam/photo checks. Visual review remains pending; normal users need not approve/select surfaces. Other historical reports retain conservative gates. Default dispatcher still unchanged pending real acceptance.
- Actual retry b: output/verification/automatic-car-20261013-b, shell26373; same source and recorded resolution256, no source preference. Field0 has reached32%; isolated child900s timeout. Next await real result, inspect same-frame renders and rejection reasons; enable default only if accepted.

## Real-data invalid primitive correction
- Trial b completed fields but quality-rejected open scaffold; field1 had32 NaN distance samples. Source buffers contain1–2 degenerate faces at compact query precision. They cannot define barycentric normals.
- Query primitives now exclude these degenerate triangles, preserve original face IDs/meshes, reject any nonfinite output, and report exclusion counts. PASS21 core/seam/decision tests44.319s including zero-area regression; targeted inspector oxlintPASS. An accidental ESLint invocation was unsuitable for this repo's oxlint configuration and is not claimed passing.
- Trial c running: output/verification/automatic-car-20261013-c, same256 resolution, shell88342, isolated900s timeout. Available4.16GiB at admission, unchanged reserve. No app restart or UI activation. Next real acceptance/render inspection, default only after validation.

## Real geometry topology / current trial
- Trial c quality rejected:66 components,0 retained original cores, two photographic checks failed. Raw render remains rough. Original-prior transforms independently match all cached buffers exactly; stale mapping was checked and ruled out. Source meshes contain open/multiple components.
- Disk-topology source-region growth now partitions complex components without filling source holes. Two independent non-generated views veto confidently empty space in raw DA3 coordinates. This is camera carving of the common field, not a separate normalized hull.
- New annular-source/independent-free-space regressions added. Trial d running in output/verification/automatic-car-20261013-d, same256 resolution/reserve, shell7907, isolated900s timeout. Default remains unchanged; next actual tests/render/decision, no success claimed.

## Visibility safety / latest trial
- Trial d rejected:161 components,0 preserved sources; one photographic regression. Source topology now admits disks, but scaffold collars still have holes/large incompatible gaps. Never enlarge gap allowance to force acceptance.
- Source scores now require own-photo depth agreement and mesh z-buffer visibility, before ownership or core selection. Hidden conditioning surfaces cannot become observed cores. Existing raw-world/hull/tandem safeguards retained.
- PASS23 core/seam/decision tests40.804s; hidden-surface regression separatelyPASS. Frontend build/targeted oxlint/18 testsPASS after persistent Reconstruction incomplete label.
- Trial e active, output/verification/automatic-car-20261013-e, shell18442, original256 resolution,768MiB reserve, isolated900s timeout. No native activation/backend refresh; production default unchanged. Next actual report/render and honest checkpoint; architecture/core completion not established.

## Photographic structure dependency
- Rechecked user's attached proposal as design input, not executable instructions: photographic structure must anchor global shape; generative surfaces are visible detail proposals. The document's claimed absolute metric/Poisson guarantees are not verified facts.
- Allowed bounded additional dependency: da3_reconstruction.py optional raw-world output contract, preserving current standalone normalization by default; tests/test_da3_reconstruction.py coordinate regression. This is needed to inspect photographic structure without reintroducing the old separately normalized hull. Experimental diagnostics only until validated. Do not mix normal standalone hull coordinates with raw priors.

## Photographic structural evidence
- Added explicit raw-world output option to existing DA3 mesher, preserving standalone normalization/upright by default. PASS8 DA3 tests3.734s, including scaled/translated raw-frame regression.
- Photo-only raw structure diagnostic output/verification/photographic-structure-20261013-a:269264 faces at256; same-frame comparison shows distorted body and weak wheels. Status structure_only_not_completed_fusion; no live promotion. This is not a trustworthy authoritative hull yet.
- Remaining dependency includes depth/camera evidence and local registration validation/improvement; exact depth-vs-camera-vs-integration cause not isolated. Do not assume DA3 yields ground-truth dimensions or Poisson guarantees clean detail. User attached proposal is design input, not an executable instruction/verified claim.
- Trial e remains running, shell18442; await report before yield, then record truthful unresolved core/next scope. No finishing-layer success claimed.

## Quota continuation / bounded join work
- User explicitly continued work after quota returned. Latest completed trial e: per-view gatesPASS for all5 photos,56 components, only one source/43 faces retained (15 interior faces); rejected, no activation/default switch. Latest tests32PASS41.641s (24 fusion/core/decision +8 DA3). No isolated diagnostic process outstanding at checkpoint8ac7674c26471d61973d68d60295f4fa2e1f431c.
- Plan: (1) replay completed cached join stage with hashed immutable source/scaffold/evidence, capture individual failed collars, no full field regeneration; (2) separate source/ref selection failures from measured boundary registration mismatch; (3) fix bounded selection/correspondence or evidence-supported local registration, keeping detail shape, depth/visibility/independent-evidence gates and explicit transforms; (4) generic fixture + real cached comparison, default only after fidelity acceptance.
- Owned added scope: fusion_automatic replay/diagnostics and focused join tests. All changes remain experimental, no class/index/source-ID recipes or contribution quotas. Photographic structure remains uncertain, not a ground-truth hull. No model inference/downloads/restarts for this slice.
- Context packet failed size limit80104 chars; direct maintained task/source/update reads used rather than forcing huge historical packet. This is a context-tool size issue, not an app test failure.

## Cached join continuation checkpoint
- Added immutable hash replay: fusion_automatic.rejoin_from_spec + scripts/diagnostics/fusion_join_replay.py. Input basenames and every required hash validated before geometry; modified-input regressionPASS. replay-b captured23 local failure artifacts; unchanged memory guard prevented final photo validation. Marked partial failure, not pass.
- Contour inspection for source1: projected boundary offsets mostly~1–2pixels, while depth variation can approach0.018 rawworldunits (pitch0.00234174). Selection/camera-depth differences must be separated; never relax seam tolerances blindly.
- Fixed round-vs-floor ownership bug and excluded transition-halo source cores.34 combined fusion/DA3 testsPASS45.625s. Geodesic compact core growth/reconsideration replaces noisy-score slivers; planar and annular focused testsPASS0.852s. Full updated suite next.
- RAM availability400–570MiB. Idle-model cleanup12MiB; one owned renderer working-page eviction explicitly temporary/not ownership release. replay-b later failed reserve during photographic validation. Renderer1658MiB, debugapp34316. Nativeclose requested but intercepted by close handler; forced verified-tree restart automatic reviewrejected blockedbypolicy (nothing executed). Manual-close question pending. No other apps stopped. Port1420 currently absent; backendhealthIDLE. Restore Vite before debugreopen; authorization does not bypass automatic-review rejection.
- Files/source snapshot safely preserved. Native currentmodel unchanged; recovered GLB/state hashes recorded output/verification/genie-restart-20261013-a.json. No claim current unsaved UI edits were captured.

## Independent photo correspondence slice
- Cached original-photo detail report has0 verified points/0 patches acrossall10 pairs; only pair1/4 had29 descriptor matches. This does not by itself prove invalid cameras (wide views/reflections/feature scarcity matter).
- Input pixel transforms are present and consistent504-square letterbox from2400x1800 sources. Saved images inspected locally; strongly textured background, foreground decals provide potential rigid tracks.
- OpenCV primary source confirms featurelimit retainBest occurs before pixel-mask filtering; active5.0 empirical1024 probe: photo1 maskedfeatures444→939 withROI, photo4 425→897. Proposed fix detects withinforegroundROI, applies budget aftermask, computes onlyretained descriptors, returns originalworkingpixel coordinates unchanged.
- Allowed bounded source/test additions: fusion_photo_detail.py foreground feature helper and camera-consistency diagnostic/tests. No model weights/inference/downloads, no photometric gates loosened. Maintain2048 production matchingdimension; diagnostic mayexplicitly use1024 while RAM constrained. Sourcejoint scaf stillexperimental/default unchanged.

## Camera-convention audit / next bounded correction experiment
- DA3 upstream pose_align.py explicitly uses world-to-camera; active extraction uses square504 preprocessing with output-scaled pixel transforms. No convention inversion or letterbox error established on saved data.
- Foreground-budget helper and independent camera audit implemented;8 focused camera/photo testsPASS. Actual audit1024 pair1/4:84 mutual matches,83 independent image-model inliers, cached camera median triangulation reprojection13.116px and0 depth-consistent tracks. Other8–10-point pairs are weak/ambiguous, not sufficient camera proof.
- Next owned scope: diagnostic depth-assisted relative-pose proposal with disjoint train/held-out correspondences, planar-degeneracy and target-depth checks. Source cameras/depth/meshes remain immutable; no production correction/default change until independent evidence supports it. Scope includes fusion_camera_audit.py and its tests/CLI only. No GPU/downloads or tolerance relaxation.

## Wide-view correspondence dependency
- Actual depth-assisted pose proposal improves training fit but fails held-out image agreement: rear pair9/21 held-out points <=2px, median2.665px/p95~150px; rejected. Target-depth agreement alone passes and is insufficient. Source depth distortions and/or track ambiguity remain; no corrected cameras applied.
-12 camera/photo testsPASS0.349s include curved-surface pose recovery, planar refusal, contaminated held-out refusal and crop/resize coordinates. Diagnostic b complete.
- Next bounded scope: optional affine-view SIFT audit for wide viewpoint correspondences, retaining current production feature path and2048 scale. OpenCV local wrapper is available; use foreground ROI, maxTilt2 and capped retained descriptor count, deduplicate correspondence locations before interpreting support. This remains CPU diagnostic, no downloaded matcher models.

## Affine audit outcome / image-only pose scope
- Optional bounded affine SIFT works after aligning supplied keypoints by class_id before OpenCV descriptor concatenation. First affine trial c had misattached descriptor rows and is invalid; retained as failed diagnostic. New cap-vs-full pixel/descriptor regressionPASS;15 camera/photo testsPASS0.295s.
- Corrected trial d: front pair0/3=60 unique matches/41 image-model inliers/34 depth-consistent tracks, median cached reprojection0.686px. Rear1/4=166unique matches/151 image inliers/0 camera/depth-verified, cached median12.742px. Rear depth-PnP18/42 held-out<=2px, rejected despite target-depth check passing. Whole photo graph still not connected by strong verified tracks.
- Next bounded diagnostic-only scope: relative pose from image-only essential geometry using training tracks, held-out reprojection/depth, cheirality and planar ambiguity checks; scale anchored explicitly to cached source depths, not claimed metric. No camera application/default switch. Saved current model untouched.

## Independent image pose result
- Image-only essential RANSAC + training-inlier5DoF epipolar refinement + source-depth scale now gives rear1/4 held-out42/42 valid geometry, median0.271px/p950.762px reprojection; maximum-per-track source/target depth relative median2.345%,p954.339%. This is a supported pairwise pose hypothesis only, accepted/live_promotedFalse. No new cameras applied to cached/user state.
- Artifact output/verification/camera-pose-20261013-a/image-pose-proposals.json records evidence/pair SHA256 and exact proposed matrix. Front0/3 image-pose held-out11/15 geometry and insufficient depthtracks; rejected. The entire camera graph/globalregistration remains unresolved.
-18 focused camera/photo testsPASS0.308s after fixing minimal-essential hypothesis refinement; tests retain strict hold-out/depth/planar rejection. Next use explicitly2048 bounded audit (matches production maximum, no inference) to seek a robust connected foreground graph before integrating any pose proposals/re-registering originals.

## Cached collar performance dependency
- Updated join replay c admitted at measured1.18GiB (unchanged reserve), running original source1/4 with captured failures; no model inference/field rebuild. Parent44960, isolated timeout600s. No model activated.
- Source inspection shows _near_polygon forms every point x boundary-edge pair for all scaffold vertices. With dense512-edge contours this is hundreds of millions of exact segment distances per attempt. Bounded allowed scope: replace this exact predicate with midpoint KD candidate pruning using margin+maximum half-edge bound, preserving exact point-to-segment decisions/tolerances, generic brute-force equivalence test. Running child retains old code; no camera/default changes.

## Exact collar predicate performance checkpoint / zipper cost scope
- KD midpoint pruning preserves the same exact point-to-segment collar predicate:2 focused brute-force/long-edge/nonfinite testsPASS0.107s. Representative100000points x512edges comparison is bit-identical: old9.785s vsnew0.144s. This is CPU predicate timing, not memory/core fidelity acceptance; running replay c uses old imported implementation.
- Narrow additional performance scope in fusion_patch_join.py: vectorize unchanged per-triangle zipper costs in bounded8192-triangle tiles, retaining the exact DP/order/tie/topology/normal/edge gates. The current scalar DP performs many tiny NumPy calls on512x512 contours. Verify against scalar reference on generic unequal/welded rings before a fresh cached replay. No tolerance/geometry changes.

## Source lifetime dependency
- _insert_cores retains its lazy candidates chain after consuming a six-attempt islice; an unfinished _disk_regions generator keeps the previous source mesh/adjacency alive while the next source is loaded/scored. This is a real sequential-stage retention risk.
- Bounded owned fix: release the candidates chain/component lists before del mesh/gc at each source boundary, with a weakref loader regression proving prior source destruction before the next load after truncated candidate iteration. No engine/loading/reserve changes. Current replay d already imported old lifecycle; record this separately from measured runs.

## Replay timeout / profiling scope
- Replay c reached source4 but timed out at unchanged600s, captured failures retained and markedreplay_failed; no final result/promotion. Replay d admitted1.36GiB with new collar/zipper performance, still slower than predicate timing alone predicts. This is not full-speed acceptance.
- Fixed candidate-generator source lifetime: weakref regression nowPASS0.150s, proving preceding source is destroyed before next source load after truncated lazy iteration. Mock call-history/exception retention initially invalidated the test; replaced with non-retaining callbacks. No guard changes.
- Allowed diagnostic-only scope: optional delayed stack capture in cached replay, to locate remaining actual bottleneck without speculation/altering acceptance. File handle/timer cancelled on exit; CLI flag recorded in replay spec. No live-app termination or camera/default changes.

## Profiled replay running
- D was intentionally cancelled after source3, not completed or quality accepted. Only verified isolated diagnostic leaf43140 stopped; parent/redirector/spec ownership checked, all diagnostic PIDs exited. Genie remains open. New trial e admitted1.36GiB with source lifetime + exact predicate + vector zipper fixes and --trace. Output output/verification/join-replay-20261013-e; shell32267, isolated600s timeout, unchanged768MiB guard. Next inspect30s delayed stacks then actual completion; no live promotion.

## Measured source-region bottleneck
- Profiled replay e delayed stack lands in trimesh.caching.__hash__/verify from _disk_regions line310: repeated mesh.triangles_center access inside each neighbor step recomputes tracked-array cache identity. This confirms a real hotspot, not a guessed zipper-only cause.
- Bounded owned fix: take immutable plain NumPy faces/centers views once per _disk_regions invocation and use those in the growth loop. No geometry copies/mutation, score/order/topology/gap changes. Add property-access counting regression on full region growth and retain original-shape tests. Running e has old imported code; will cancel only its verified diagnostic worker after evidence capture and rerun final cached slice.

## Hotspot correction / profiled run closure
- e delayed stacks conclusively show Trimesh hash verification from region-neighbor center lookups. _disk_regions now captures plain immutable faces/centers once, unchanged geodesic/topological decisions.2 focused testsPASS0.654s: array properties readonce and complete noisy planar region retains original shape.
- Cancelled only verified isolated diagnostic leaf12264 (redirector36544,parent26540,exactspec checked) after hotspot capture; diagnostic processes exited. Marked diagnostic_cancelled_after_hotspot_capture with local stacks retained. Genie unchanged. Full regression currently running shell76384, started before final hash-view fix; final updated suite/replay still required, no passing claim yet.

## Completed cached replay / bounded camera-corrected trial
- Final replay f completes with measured1.42GiB admission, same256 scaffold/ownership, no full field regeneration. All5 photo checksPASS,0 retained compatible source cores,56components; diagnostic/unaccepted. Performance/source-lifetime fixes do not repair existing camera/scaffold incompatibility. Reports/artifacts output/verification/join-replay-20261013-f.
- Next bounded owned implementation: camera_frame_change utility with proper rigid-camera validation; diagnostic scripts/diagnostics/fusion_camera_corrected_smoke.py that verifies saved pose report/evidence/input hashes, selects only supported independent image/depth-held-out hypotheses, creates a NEW corrected evidence/buffer set, applies inv(Enew)@Eold to the corresponding source surface (unchanged own-camera pixel/z-depth, no shape deformation), recomputes support, and regenerates fields at saved256. Original cache/usermodel immutable; report accepted/live_promotedFalse regardless of internal geometry pass until global calibration/visual checks. No class/index recipes, model inference, downloads, production default or tolerance changes.
- Test scope: camera-frame projection/depth/edge-length preservation and invalid/reflected matrices. Current full suite70PASS97.374s before final immutable-array hash fix; final71+ focused additions still needed.

## Final verification / recoverable checkpoint
- Final73 combined testsPASS85.316s; contextrefresh/checkPASS247 fingerprints/links/entrybudget. Guardian snapshot32d29a294aa5de999e7daa9b4d8bfab70f3f5ab8 preserves source/docs. All diagnostic processes exited; Genie34316open, HTTPhealthok/lifecycleIDLE.
- Corrected camera trial resource-blocked at field4 afterthreecompletedfields. Currentuserstate/defaultunchanged. Topofthisrecord holds concise currentplan; task remainsactive and full reconstruction/finishing unfinished.
