# Adaptive region assembly and close-up reconstruction

Status: implementation in progress, October 9, 2026. User authorized this plan. Resolution controls and shared preview shading are implemented; the car assembly prototype fails seam acceptance, close-up reconstruction is incomplete, and CADFit has passed only a bounded synthetic ring fit. See [implementation evidence and next work](tasks/2026-10-08-adaptive-assembly-build.md). This target supersedes base-preserving projection; neither legacy correction nor planar cuts completes Fusion.

## Required behavior

Assemble complementary surface patches without privileging any whole-model base. Contribution shares emerge from visible coverage, resolved detail and geometric consistency; never enforce equal shares. A well-registered headlight close-up should improve that headlight without reshaping the rest of the object. Additional useful photographs should reduce unsupported regions or resolve finer structure. Duplicate, blurred, contradictory or unregistered photographs must not automatically raise confidence or polygon count.

Overlap has two roles: locating patches in one coordinate system, and checking their consistency. Low overlap is not grounds to discard complementary surfaces. However, no overlap or bridging evidence means relative placement can remain ambiguous; preserve alternative/uncertain placement rather than fabricate precise alignment.

## Proposed mathematical contract

These are engineering objectives to implement and calibrate, not validated accuracy equations. Keep independent photographic evidence separate from generated shape hypotheses.

For photograph i and surface patch p, define a dimensionless weight:

`w_i(p) = V_i * Q_i * A_i * R_i * D_i * min(rho_i / rho_ref, rho_cap)`

- V: visibility, valid subject mask and occlusion eligibility; zero when the surface is not observed.
- Q: local usable sharpness/exposure, including downweighting reflections and textureless matching uncertainty.
- A: viewing-angle suitability, penalizing grazing views.
- R: local camera/registration reliability derived from match residuals and uncertainty, not a whole-photo pass/fail flag.
- D: redundancy discount for near-duplicate photographs; duplicate copies do not count as independent support.
- rho: effective resolved pixels per surface-length unit after crop transforms and blur, not uploaded image dimensions. Cap its influence so one large image cannot overrule geometric contradictions.

Score candidate surface k for patch p by robust, visibility-aware reprojection/depth/normal residuals from applicable photographs:

`C(k,p) = sum_i(w_i(p) * robustResidual(i,k,p)) / (epsilon + sum_i w_i(p)) + lambda_u * uncertainty(k,p)`

Do not score a candidate using its own generated depth as independent confirmation. Use spatially held-out correspondences where practical; geometric agreement and provenance remain separate. An unobserved patch receives an explicit inferred-completion label/cost rather than a falsely excellent zero residual.

Choose coherent surface ownership with an adjacency objective:

`E(L) = sum_p C(L_p,p) + lambda_s * sum_(p,q) seamCost(L_p,L_q)`

Seam cost measures positional/normal mismatch and transition complexity, with boundaries allowed at supported feature edges. Labels identify surface proposals, including measured local surfaces; they do not prescribe contribution quotas. Do not average competing sharp surfaces into a blurred middle surface. Coarse ownership can be solved on a patch graph; retain fine source triangles inside selected patches.

Adapt target local edge length using effective image detail and recoverable geometric uncertainty:

`h(p) = clamp(max(s / rho_best_reliable(p), k_sigma * sigma_geometry(p)), h_min, h_max)`

Here s is the desired resolved pixels per edge and sigma_geometry is positional uncertainty. All lengths share the aligned object's units; metric scale is not claimed without a scale reference. A sharper registered close-up reduces the pixel term. Independent, suitably separated views can reduce uncertainty. Single-view ambiguity can keep geometric resolution bounded even when texture resolution is high. Constants, caps and thresholds require a focused check, not arbitrary accuracy promises.

## Immediate delivery order

### 1. Correct controls and comparison

- Share comparison lighting/materials, framing and normals policy between candidate and result views; show asset identity, triangle count and actual generation settings.
- Expose 128 / 256 / 384 / 512 geometry extraction controls in multi-photo intake. Proposed default: 384, subject to one hardware smoke; lower options remain available. Persist the choice and prevent reconnect/hardware refresh from overwriting it.
- Distinguish regenerating candidates at higher resolution from reassembling cached candidates. Explain that old meshes are not upgraded by changing a selector.
- Show supported/inferred/conflicting regions and actual patch sources; replace base/donor language only when the new algorithm is active.
- Entry points: MultiImageInput.tsx, useGenerationSettings.ts, FusionInspector.tsx, Viewport3D.tsx, App.tsx and server.py. Keep existing files' unrelated edits intact.

### 2. Establish coverage and close-up registration

- Preserve full source images and explicit crop/resize/intrinsics transforms. Build a photo overlap graph using verified correspondences; classify whole-object and detail views by registered footprint, not filenames or semantic assumptions.
- Register close-ups to local regions using original-pixel features and established cameras/geometry; handle focal/zoom differences. Use coarse-to-fine matches with residual/uncertainty reporting. DA3 whole-object resized evidence alone is insufficient for fine detail.
- Keep uncertain/disconnected photo groups inspectable. If automatic placement is ambiguous, expose optional user region correspondence and label the placement provisional until verified.
- Use all eligible photos as evidence. Keep a bounded sequential whole-object candidate budget, but schedule additional local jobs for novel coverage/detail; do not silently discard close-ups because four global candidates already exist.
- Entry points: fusion_engine.py, fusion_pipeline.py, fusion_evidence.py, fusion_regions.py; introduce a focused local-registration module. Inspect model unload/lock paths before adding any inference.

### 3. First real complementary-region assembly

- Select connected patches using the costs above from all registered candidate surfaces and reliable depth surfaces. A computational coordinate reference is allowed; it must not own all unsupported topology by default.
- Copy selected patch interiors with their detail intact. Trim overlapping boundaries, reject intersecting/conflicting joins, and reconstruct only narrow transition bands with adaptive local surface extraction/remeshing.
- Allow changed connectivity and triangle count. Use inferred completion only for explicitly unsupported gaps. Retain unresolved hypotheses and the previous valid version if joins fail; never report an unchanged base as successful assembly.
- Introduce a separately versioned assembly path. Existing fuse_selective is a legacy comparison; the old implicit switch is not the replacement because it still anchors ownership on a base and has recorded fragmentation.
- Entry points: fusion_regions.py, new patch-assembly module, fusion_geometry.py, fusion_engine.py and fusion_cached.py. Record triangle/patch provenance, transforms, seam diagnostics, rejection reasons and effective resolutions.
- First gate: complementary synthetic surfaces with deliberately distinct features must both survive in one assembled mesh; ownership must not merely count moved base vertices. Then inspect the existing photo set once.

### 4. Actual close-up geometry, then incremental refinement

- Use locally registered overlapping detail views for a bounded local multiview depth/surface reconstruction. Prototype correspondence-supported local geometry first; select a local depth/refinement adapter only after demonstrating adequate detail. Existing fixed-resolution DA3 must not be assumed to recover it.
- A single close-up can improve texture, boundaries and a proposed local shape, but cannot uniquely determine arbitrary 3D relief. Keep that relief inferred unless supported by depth or independent views. Do not convert every RGB edge/reflection into geometry.
- Extract/assemble only the affected patch at the detail-supported edge length h(p), retaining context around its seam. No fixed 1.5%-span displacement restriction or base connectivity constraint.
- Cache registration, ownership and local surface artifacts. New photos invalidate only affected regions and seams. Reject harmful updates locally while preserving genuinely useful new regions; retain immutable before/after versions.
- Gate: adding a registered close-up pair increases resolved geometric detail in its matching region; unrelated regions remain stable. A duplicate or blurred photo must not increase claimed evidence. A low-overlap set must report uncertain joins honestly.

### 5. CADFit regional structure fitting

- CADFit is an explicit planned integration, selectively applied to suitable manufactured regions after assembly/local reconstruction and before final texture baking. Proposed targets include planar panels, cylindrical surrounds and other supported structured parts; suitability is determined from geometry and evidence, not object-specific hardcoding. Organic or irregular regions stay as reconstructed meshes.
- Feed existing valid reconstructed meshes or isolated region proxies to the mesh-only adapter; never invoke CADFit's bundled image-to-CAD/Hunyuan generator. Keep full-resolution originals separate from simplified fitting proxies. Check whether the adapter requires closed inputs; if a regional proxy requires temporary caps, exclude those caps from evidence scores and the final surface.
- Treat a fitted CAD surface as another regional proposal k in C(k,p), evaluated against registered photographs, close-up evidence and seam compatibility. CADFit does not establish independent photographic support, decide the object's global shape, or receive a privileged contribution quota.
- Fit coarse structural parameters on the proxy, then evaluate against the original detailed region. Accept only when structured geometry improves the relevant fit without erasing supported small features or genuine asymmetry. Retain fine detail as separate surface patches where necessary; tessellate accepted CAD surfaces using the local resolution budget h(p), not a coarse global export setting.
- Splice accepted regions through the same patch-boundary checks as other proposals, retaining source identity, fitted parameters/program when available, transforms, before/after meshes and rejection reasons. Failed, unsuitable or timed-out fits preserve the assembled result and report that CADFit was not applied.
- First engineering action: inspect preserved translation/revolve/fitting artifacts and implement validated stage resumption if the runtime supports it; do not claim resume exists. Validate source revision, input/proxy hashes, transforms and parameters before reusing an intermediate. If resumption is infeasible, run one bounded small-region fit rather than repeating the full-model preprocessing loop.
- Preserve the isolated pinned runtime, Windows compatibility fixes, one contour worker, process-tree timeout and 2 GiB free-RAM guard. Schedule fitting when model workers have released memory. Previous whole-model fit timed out at about 600 seconds without final STL/program/IoU outputs; it is not an accepted result. See [CADFit experiment record](tasks/2026-10-08-fusion-cadfit.md).
- Entry points: genie3d_api/fusion_cadfit.py, scripts/diagnostics/fusion_cadfit_experiment.py, isolated_worker.py and the new assembly/provenance interface. Add an optional structured-refinement control only once the adapter returns a validated result; until then show experimental/unavailable status honestly.
- Gate: one suitable bounded region produces a usable fit within memory/time limits, retains close-up-supported detail, joins without new boundary/intersection defects, and has an inspectable before/after comparison. Also verify rejection leaves the original region intact. Integration is experimental until that gate passes; core assembly remains usable independently.

### 6. Deliver a reviewable result

- Geometry-only close-up comparison under identical rendering, with contribution overlay and observed/inferred labels. Texture baking follows geometry acceptance so texture cannot conceal missing relief.
- Check manifoldness, intersections and seams. Preserve experimental visual output when print validation fails, but withhold a misleading printable-success claim.
- Run sequential GPU workers and bounded local tiles for the 8 GB VRAM / 16 GB RAM machine. Report actual extraction/local resolutions and resource-driven reductions. No silent downgrade to 128.
- Keep checks focused: registration transforms, ownership/seam preservation, duplicate evidence handling, one existing-set run, one close-up addition and one bounded CADFit region. CADFit is a planned refinement slice; it must not block inspection of the core assembly. No broad model benchmark or unrelated splatting integration before this path is inspectable.

## Completion criteria and next action

This is complete only when complementary regions can change the assembled surface topology, a correctly registered close-up can add supported local geometric detail, contributions reflect the situation, and the UI reports actual resolution and uncertainty. More polygons or donor counts alone do not satisfy it.

The CADFit slice additionally requires one evidence-validated regional fit and a working rejection/fallback path. A timeout, intermediate sketches or a coarse fitted shape that removes observed detail do not complete that slice.

Next implementation action: replace the rejected planar-cut seams with locally aligned, evidence-selected patch boundaries, then prove registered close-up detail insertion. Preserve the successful controls and CADFit adapter tests. Higher-resolution inference and real regional CADFit acceptance remain pending; do not spend the next slice tuning selective donor displacement.
