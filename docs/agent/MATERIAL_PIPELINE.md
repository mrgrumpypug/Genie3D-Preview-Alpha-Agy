# Material pipeline qualification

**Current user RAM policy:** [RAM_POLICY.md](RAM_POLICY.md) supersedes earlier host-RAM reserve/admission/wait requirements here. The 3 GiB admission, 768 MiB abort and RAM-based automatic-atlas policies are removed; [runtime verification](RAM_RUNTIME_FIX_2026-11-11.md). GPU constraints and correct streaming/ownership remain. Earlier blocked-trial descriptions below are historical and do not authorize reintroducing those cutoffs.

## November 13 — Semantic material classification, clean PBR synthesis & 3D topology rebuilding
Upgraded the experimental **Semantic Materials** (`SemanticMaterialsToggle`) and **Rebuild materials** (`MaterialEditor` / `/api/materials`) pipeline in [topology_rebuilder.py](../../genie3d_api/materials/topology_rebuilder.py), [reconstruction.py](../../genie3d_api/materials/reconstruction.py), [material_seg3d_provider.py](../../genie3d_api/materials/material_seg3d_provider.py), [routes.py](../../genie3d_api/materials/routes.py), [jobs.py](../../genie3d_api/materials/jobs.py), and [reconstruction_provider.py](../../genie3d_api/materials/reconstruction_provider.py):
- **Semantic classification (`9` MIO++ classes)**: Classifies mesh/texture regions into `fur`, `metal`, `painted_metal`, `plastic`, `glass`, `rubber`, `wood`, `fabric`, or `skin` (`classify_region_material`), extracts fleck-free illumination-clean base colors (`extract_clean_reference_color`), and synthesizes directional/procedural PBR maps (`_procedural_detail`, `synthesize_region_clean_appearance`) plus GLB `BLEND` alpha support when `opacity < 0.99`.
- **Topological label propagation & 3D topology rebuilding**: Propagates semantic/reference regions cleanly across connected mesh topology (`propagate_reference_regions_across_topology`) and rebuilds 3D vertex/face topology by material (`rebuild_mesh_topology_by_materials` in `reconstruct` / `revise` when `rebuild_topology=True`, and `rebuild_face_topology_by_materials` in `MaterialSeg3DProvider.process()`): crease-aligned material boundary fairing, volume-preserving Taubin smoothing for hard/smooth classes (`metal`, `painted_metal`, `plastic`, `glass`), and 3D normal-aligned micro-relief for `fur`, `fabric`, `wood`, and `rubber`.
- **Routes, client & viewport**: Exposed `rebuild_topology` (`reconstruct` default `True`, `revise` default `False`) and `validate_only=True` route dry-run; added `SEMANTIC_MATERIAL_PRESETS`, `Rebuild 3D topology` checkbox, semantic preset selector, `Clean reference color` toggle, and `3D surface relief` slider in [materialClient.ts](../../genie3d-app/src/features/materials/materialClient.ts) and [MaterialEditor.tsx](../../genie3d-app/src/features/materials/MaterialEditor.tsx); preserved `opacity`, `transparent`, and `depthWrite` in [Viewport3D.tsx](../../genie3d-app/src/components/Viewport3D.tsx) for textured/exported GLB viewing while keeping clay mode opaque.
- **Verification**: Python `unittest` (`68` tests `OK` in `26.026s`), frontend Node tests (`7/7` pass), `tsc -b && vite build` (`1.38s`), and headless Edge Playwright verification (`material_editor_verify.mjs` -> `status: "passed"`, `0` errors in `output/verification/material-editor-semantic-20261113-final`). Live GPU SuperMat/Hunyuan inference on a new photo in the running desktop app was not executed in this session. [Task](tasks/2026-11-13-semantic-material-topology-rebuild.md).

## November 5 — Photographic cameras matched to the final Fusion surface

Material reconstruction now makes bounded local corrections to each saved Fusion
camera against the final, unchanged surface before estimation/baking. Rotation is
bounded to8degrees per axis, camera translation to8/8/12percent of scene distance,
and focal scale toexp(±0.10). A correction requires silhouette IoU>=0.85 and an
improvement>=0.025 at both224px and native source resolution. Almost-aligned views
remain unchanged; identical camera/mask fits are reused. Saved Fusion state is never
rewritten. Cancellation precedes this CPU work; RAM telemetry cannot deny it. Silhouette acceptance
does not prove interior correspondence; the existing mask, front-face, edge,
occlusion and3percent fitted-depth rejection remain unchanged during baking.

Exact six-photo CPU replay b raises the observed atlas fraction from15.726percent
to28.992percent, with71.008percent inferred and zero uncovered. All12saved learned
estimator inputs are decoded-pixel-identical before maps may be reused; no new
inference was needed for this projection correction.607864triangles and normals
remain intact; actual Three views/export and portable property revision pass.
Rear markings/boundaries improve visibly; frontal gloss/patchiness remain. The
atlas fraction is coverage, not a measurement of photographic accuracy. Per-view
silhouette/depth-fit/trusted-pixel/contribution diagnostics now accompany coverage.

A separately preserved two-view color/physical-agreement trial adds only0.145percent
of atlas coverage on this set and is not shipped. Production retains the original
coverage classes/UI and rejection thresholds. Further gains require better interior
photo-to-surface correspondence, not a looser acceptance threshold. Details and
artifacts: [owned task](tasks/2026-11-05-fusion-material-evidence.md).

## November 3 — general-subject alignment and Fusion controls

Follow-up: the user's actual six-photo Fusion job2b2df6d0 completed geometry but
failed automatic-atlas RAM admission and delivered no textures. The earlier
single-reference car trial below did not validate that fresh Fusion path.
Material admission and estimator stage boundaries now wait up to180seconds for
headroom, with cancellation and the original budgets/reserve retained. Remaining
host model owners are released after shape workers exit. Failure stays visible
in version provenance and the viewport, with a Retry materials action.

Rebuild materials uses saved Fusion photos/cameras when no replacement reference
or camera is chosen. `/materials/reconstruct` accepts `use_fusion_sources` with a
validated `source_job` and uploaded GLB; it rejects a changed surface before any
GPU reservation. No client filesystem paths or shape regeneration are accepted.
Choosing a custom reference retains the explicit single-reference/alignment path.
The exact six-photo viewport/API retry712f276c completes in578.17seconds with
607864triangles unchanged, a1024atlas,406editable regions and zero uncovered texels
(15.726percent observed/84.274percent inferred). Actual viewport final Textures ON,
real revision/history/keep, Three.js relighting/export and portable property edits
pass. Reopened normals match within1.47e-8. No shape inference was repeated.

November5 final preview check starts from Textures OFF and verifies that a material
revision enables texture display before Keep. The late onPreview fix also applies
to reconstruction previews; compare/undo/redo remain available. The initial preview
verifier clicked static label text rather than the actual switch and was corrected.
The separate recovered `.genie3d` project retains both geometry-only and textured
versions, all6photos/selections and saved reconstruction state; native reader,
archive CRC and active textured GLB hash checks pass. Original project/assets remain
unchanged. See [owned task](tasks/2026-11-03-material-car-fusion.md) for artifact paths
and final build status. Texture presence is verified; gloss, speckling and geometric
distortion still need visual quality review.

Genie Fusion now exposes the same experimental Semantic Materials switch as
single-image generation under Pipeline options, with local backend readiness and
Remember my 3D options. The flag reaches `/reconstruct` and the existing calibrated
material stage; materials enable texture display even when Photo textures is off.
Camera/evidence preparation failures reach the completion material report and
visible failure message while preserving the completed geometry.

The retained frontal car failed before learned inference because the old camera
fit scored0.829 against the0.90 silhouette gate. Per-orientation framing, bounded
multiple starts, roll/lens fitting and224px refinement improve that exact saved
car to0.909161 without deforming geometry or reducing the gate. Silhouette agreement
still requires interior/hidden-surface review. Full material verification is recorded
in the [owned task](tasks/2026-11-03-material-car-fusion.md); do not infer arbitrary-object
quality from camera acceptance. Build,22frontend checks, browser single/Fusion
readiness/keyboard/settings checks and49backend checks pass; a separate full-job
failure-report regression also passes. The idle managed API was refreshed to load
the revised source while retaining the desktop; the native release was rebuilt.

Fresh saved-car reconstruction completes in558.41s with771970triangles unchanged,
1204editable reference regions and a2048atlas:11.895percent observed,88.105percent
inferred, zero uncovered. Measured treeRSS peaks4.18GiB with2.22GiB minimum freeRAM.
Actual Three.js neutral/warm/cool and side/back renders/export plus reopened portable
property revisions pass; normals match within4.78e-8. A verifier initially selected
a tiny reference region without trusted atlas texels; it now verifies a present
region and keeps failure evidence. Original mesh SHA remains unchanged. Excessive
gloss and generated-surface speckling remain visible; completion is not acceptance
of exact photographic appearance. Saved five-photo Fusion observations/cameras also
validate, but a fresh full Fusion shape/material run was not repeated.
Actual viewport/editor/API car revision, undo/redo and keep-version pass in live-h.
An earlier fixture used a nonexistent API-root URL for a nested diagnostic GLB;
its local source route was corrected, with the failed report retained. No material
inference was substituted. Physical native interaction remains unrun.

## November 3 — Materials reference intake

The Materials editor reference control supports Choose file, an inline searchable
Media Library picker, sidebar Media Library image drags, Explorer file drops, and
browser image File/URL/HTML drops. Drop one image onto the reference area. Successful
choices show a decoded preview and filename and reset camera alignment/adjustments.
They do not load another project or change sidebar library selection. Invalid or
multiple-image drops keep the previous reference. A slow older library read cannot
replace a newer choice; align/rebuild waits for reference intake.

Browser URL reads use the browser's ordinary access rules. If a website blocks
image access, the control asks the user to save the image and drop the local file.
No arbitrary filesystem or remote-fetch backend endpoint was added. Production
frontend/native release builds, 11 existing focused frontend tests and the actual React editor
fixture pass, including reference FormData, camera reset and existing revision/
history/keep behavior. Desktop/narrow screenshots inspected; physical native drag
interaction remains unrun. See [owned task](tasks/2026-11-03-material-reference-intake.md).

## November 2 — reference-driven reconstruction

Current Semantic Materials dispatches `ReconstructionProvider`, replacing the
classifier/recolor default described in the historical qualification below.
The owned [reconstruction task](tasks/2026-11-02-material-reconstruction.md) records
failed trials and the latest acceptance status. Advanced PBR alone remains
separately gated; selecting both flags uses one reconstruction/PBR stage.

The local pipeline fits or accepts a calibrated camera, estimates illumination-free
albedo and roughness/metallic with pinned SuperMat, generates unseen appearance
with the installed native Hunyuan paint model, and transfers observations using
signed visibility, alpha and depth rejection. Saved Fusion observations include
their actual crops, camera and canonical transforms. Observed pixels take priority;
generated hidden surfaces are labeled inferred. UVs store detailed maps and editable
region masks; material substance classes never average black/white painted regions.
SAM2 proposes appearance regions, with appearance boundaries retained if it fails.

The viewport Materials editor can rebuild a saved mesh, adjust camera alignment,
select/rename/recolor regions, edit roughness/metallic, correct reference masks or
paint regions on the model, compare before/result, undo/redo and keep a new version.
The uploaded mesh remains recoverable. GLB metadata embeds reference/masks and
immutable base maps so later property revisions do not compound color changes.
The three-dimensional brush uses surface adjacency, not proximity alone.

`/materials/reconstruct`, `/revise`, `/inspect` and `/alignment` accept bounded
uploaded assets, never arbitrary client filesystem paths. Jobs use existing
hardware reservation, status, cancellation and download contracts. Progress stays
below completion until export finishes. An identical legacy pre-material triangle
surface can supply original smooth normals; different/sculpted surfaces are rejected.
Seam duplication preserves original normals without geometry decimation. Scene
flattening explicitly retains transformed normals; Three.js node extras retain
the editable document. Viewport normalization stays out of material snapshots and
portable GLB exports, so saved cameras and surface correspondence remain valid.

Local installation: `scripts/diagnostics/provision_supermat.py` records pinned
source/base/weights and SHA-256 receipts under the configured weights directory.
`GENIE3D_SUPERMAT_PYTHON` can select the compatible owned runtime. The provisioner
does not install dependencies into the app environment. Native paint weights and
its original CUDA rasterizer/runtime are also required. No hosted inference or
Linux/hypervisor is required for this reconstruction path.

Workers load sequentially and exit to release model tensors. SuperMat retains
native512/FP32 estimation; native paint retains its original512/FP16 inference.
App-owned meta/checkpoint streaming removes redundant CPU checkpoint copies without
changing model math or weights. Auto atlas selects1024/2048/4096 using geometry density
and GPU capacity; host-RAM readings cannot change it. An explicit size is never
silently reduced. GPU admission and actual allocation-error handling remain;
there is no host-RAM admission or emergency-abort floor. Real native six-view paint-r
uses block residency below10.5GiB freeVRAM, completing at3.91GiB allocated/6.50GiB
reservedGPU and3.26GiB peak workerRSS (3.69GiB minimum freeRAM). All six PNG views
are byte-identical to the fully resident model. The latter reserved10GiB on WDDM
and is not the limited-device policy. SuperMat direct FP32 reads reduce its measured
treeRSS from5.61GiB to3.44GiB with identical maps; peak allocatedGPU5.88GiB.
More capable hardware can retain models or larger atlases according to live
headroom; no GPU-name profiles are used.

Fresh real API reconstruction c completes in480.30s, retaining694352triangles and
all surface coverage:31.21percent observed/68.79percent inferred. Actual Three
neutral/warm/cool/side/back rendering, GLTFExporter and later portable property edits
pass; supplied normals match within4.84e-8. Actual viewport/editor/API revision,
undo/redo and keep-version pass in live-h, including source-frame snapshots. Focused
checks:50backend,4checkpoint CPU/CUDA,12frontend plus production build and browser
fixtures pass. Native interactive desktop operation and arbitrary-object/stronger
hardware quality remain unqualified. Visible inferred texture flecks and geometric
gloss remain; this is an editable material proposal, not exact reference acceptance.

Repeatable checks from the repository root, using a new output folder each run:

```powershell
.\venv\Scripts\python.exe -m unittest tests.test_material_reconstruction tests.test_material_runtime tests.test_dual_material_intelligence tests.test_fusion_routes -q
node scripts/diagnostics/material_editor_verify.mjs output/verification/material-editor-NEW
node scripts/diagnostics/material_live_verify.mjs <saved.glb> <matching-reference.png> output/verification/material-live-NEW
node scripts/diagnostics/material_asset_verify.mjs <result.glb> <camera.json> output/verification/material-asset-NEW <before.glb>
```

The live diagnostic uses real models/API, takes an exclusive generation reservation,
and saves a review asset without modifying the user's active project. Run only while
the API is idle. Single-reference backside appearance, geometry-reference mismatch
and material plausibility still require review. Photoreal output for arbitrary
objects/stronger hardware is not established by the panda trial.

Historical continuation: [owned task](tasks/2026-10-29-material-backend-qualification.md).
The following records the previous classifier/SUPRA experiments; it is not the new
Semantic Materials default. Full SUPRA-Tex and an accepted dog result remain unfinished.

## Runtime contract

Semantic inference uses the authors' pinned SAMvit/UPerHead furniture checkpoint in an owned separate Python3.11/Torch2.1+cu118/MMCV2.1/MMSeg1.2.2 worker. Strict state loading, artifact/source hashes, exact20class schema, deterministic seed42 and native1024 resolution are checked. Worker exit releases live GPU tensors; geometry model owners are released before dispatch. App venv is unchanged.

All five category config/checkpoint pairs are installed, but only furniture inference is qualified. Readiness binds category/checkpoint qualification and installed runtime files without importing Torch. Unsupported/uncertain predictions become Unknown. The trained path bypasses old vehicle/organic templates; canine/fur/eye recognition is not established. Semantic mesh projection/backside propagation remains approximate.

Normal Advanced PBR requests report `supratex_setup_required` and preserve input without silent image-rule substitution. Only explicit regression fixtures enable `observation_pbr_local`. Hunyuan's weight-root override cannot redirect SUPRA artifacts. Zero resource estimates for setup-required mode mean unqualified, not measured zero consumption.

Settings fetch capabilities on mount/focus with timeout, stale-request suppression and cleanup. Unqualified features cannot be newly enabled; existing selections can be turned off. Tips distinguish segmentation from color reconstruction and print qualification.

Legacy UV work has an owned120second worker,5second heartbeat and cancellation. Atlas loops expose counters/cancellation/stable ordering. Optional stages atomically save `before-materials.glb`; existing checkpoints are retained. Local PBR preserves existing albedo pixels/resolution; semantic slots avoid double-tinting those maps. Vectorized face voting retains prior tie behavior.

## Viewer and export

Dense topology checks copy arrays to a module worker. Above250,000triangles, initial spin is off, DPR1 and idle viewing renders on demand; orbit/tools/spin/hub transitions remain live. Unused native mesh serialization was removed. Source/export geometry is not decimated.

Loaded maps, vertex colors and material slots control appearance availability independently of stale generation metadata. Reopened textured GLBs default Textures ON. Clay display changes are restored to original map/color/roughness/metalness/vertex-color/emissive properties in export clones.

## SUPRA-Tex host and integration blocker

User approved VirtualMachinePlatform enable without reboot. Elevated script succeeded; hypervisor remains inactive and WSL import reports HCS_E_HYPERV_NOT_INSTALLED. No reboot occurred. A user-controlled reboot is the next host prerequisite; do not retry unchanged imports or change global WSL/boot configuration blindly.

Pinned source and SHA-verified Ubuntu24.04.5 rootfs are staged under output/experiments. Completion/adapter, four TRELLIS VAE pairs, MoGe-2 and complete33GB Qwen base are downloaded/hashed. The old download and subsequent one-shot revalidation finished successfully, with independent Qwen/MoGe receipts and complete completion receipts. All transfer processes exited. Weight completeness does not qualify inference or mesh alignment.

[Pinned API](https://github.com/Supra-3D/SUPRA-Tex/blob/e1c5c02805225d33b82fc9d69dd5ebd623d1f2e0/supratex/inference/pipeline.py) requires a dedicated Linux Python3.10/Torch2.6+cu124/CUDA12.4 native runtime, completion/config/normalization and TRELLIS VAEs. Learned2D PBR additionally requires its adapter and Qwen base. Prior unsupported kwargs and guessed camera adapter were removed. [GPU qualification](https://github.com/Supra-3D/SUPRA-Tex/blob/e1c5c02805225d33b82fc9d69dd5ebd623d1f2e0/docs/gpu_compatibility.md) does not establish8GB support. Actual memory/offload checks remain required.

Input mesh must match the camera/reference frame. Inspect silhouette and trusted observation coverage before claiming alignment. Upstream decoding/export can change topology and UVs; geometry-preservation/rebaking policy needs implementation and qualification. Downloaded weights alone cannot enable it. A successful classifier does not prove a correct final asset.

## Repeatable evidence

### Native2D frontier (continued work)

A separate Windows Python3.10.21/Torch2.6+cu124 frontend runtime uses the pinned Qwen source and complete original weights. Original CPU offload and retaining CPU tensor views both hit the768MiB RAM reserve; those failed trials remain recorded. App-owned checkpoint streaming follows existing Hunyuan ownership: strict complete keys/shapes, bounded16MiB byte reads, current GPU block only, meta placeholders between calls. Four focused original-byte/CUDA numeric/cleanup checks pass; vendor source/weights/dtypes/resolution are unchanged.

Triald real1024 prediction passes functional map/alpha/source checks:66.84s inference,107.89s including hashes/imports,1.82GiB peak process-tree RSS,4.30GiB minimum freeRAM,4.36GiB peakCUDAallocated/6.42GiB reserved. **Physical quality is unaccepted**: albedo retains eyes/fabric, but opaque plush metallic median is1.0, implausible for this reference. No full3D PBR enable/replacement followed this experiment.

Repeate was resource-blocked before model loading by unrelated system memory pressure. The diagnostic now requires3GiB launch headroom, keeps its768MiB emergency reserve and yields its own worker if app generation starts. Source/lock hashes are recorded; subsequent streaming experiments explicitly enforce deterministic Torch algorithms without changing adapter/config bytes. Two successful matching deterministic runs and real MoGe camera estimation remain pending sufficient headroom. MoGe/utils3d are installed and dependency checks pass. Active IDE/user processes were not stopped; user input on freeing RAM or queuing GPU checks is pending.

```powershell
.\venv\Scripts\python.exe scripts/diagnostics/material_frontend_verify.py --reference output/d149b297_input.png --output output/verification/material-frontend-NEW --streamed-checkpoints
```

```powershell
.\venv\Scripts\python.exe scripts/diagnostics/material_runtime_verify.py --output output/verification/material-runtime-NEW
.\venv\Scripts\python.exe scripts/diagnostics/material_learned_verify.py --reference output/d149b297_input.png --mesh output/d149b297.glb --output output/verification/material-learned-NEW
node scripts/diagnostics/viewport_dense_verify.mjs output/d149b297.glb output/verification/viewport-dense-NEW
node scripts/diagnostics/material_controls_verify.mjs output/verification/material-controls-NEW
```

Real CUDA harness runb passes identical repeated prediction hashes, worker cleanup, unchanged source and full1,765,912faces/bounds/base textures after GLB reopening.82.3s total including two extra reference passes; full material pipeline55.5s. Worker measurement4.1-4.6s after imports, peak2.54GiB CUDA. Result is Fabric+Unknown and retains original bad dark albedo; **visual/print acceptance pending**.

CPU runf passes19checks, repeated GLB hashes/maps/geometry and exact voting;20,480face voting4.56x faster in that trial. Nine Fusion route regressions pass. Build/27focused frontend checks and actual controls browser fixture pass. Live unqualified PBR returns409 before geometry; single-image UI displays its detail. Final idle API refresh23968/launcher33472 retained desktop36304. Dense-GLB browserc passes worker,DPR1,orbit,zero idle draws,toggle and clay export. Browser chose Intel Iris Xe; native GPU/performance acceptance remains separate. Initial load still roughly0.8s timer gap.

Original dog GLB retained:1,394,542UV vertices,1,765,912triangles,51,118,124bytes,1024atlas,base-color mean near14/255. That job requested Advanced PBR only; Semantic Materials was off.32collapsed triangles leave print qualification inconclusive. Idle backend-only refresh retained the desktop; no Windows reboot. Broad context fingerprint/index check still fails; no broad refresh.
