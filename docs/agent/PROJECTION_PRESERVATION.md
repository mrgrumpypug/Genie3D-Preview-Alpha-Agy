# Source preservation, frontal detail projection, and project state

2026-09-13. Proposal update following the user's projection notes. No application implementation or model tests performed.

## Required architectural distinction

Preserve the original image and approved alpha at source resolution. Hunyuan's small white-composited input is one disposable derivative. Its encoder requirements do not govern the resolution or alpha policy of projection, editing, or project storage.

```text
Project source image + source-aligned approved alpha (versioned)
  ├─ Hunyuan-specific framing → 512 RGB → 518 encoder → saved base mesh
  ├─ High-detail projection source / ROI + mask + coordinate transforms
  │    → inferred or authored depth/normals/detail map (saved if used)
  │    → editable projector operation → preview → baked mesh revision
  └─ source/selection editor + navigation + future save/reopen
```

Alpha is necessary but insufficient for undo/redo: it cannot restore old selections, previous mesh geometry, projector settings, or RGB lost beneath transparency. Keep original file bytes, a canonical orientation/color interpretation, mask revisions, and the base mesh. Generated images/tensors must never replace these assets.

For already-transparent sources, retain original alpha separately from editing state if needed, but define whether the approved mask is final effective coverage. Do not multiply the same alpha twice. Derived falloff weights are not edits to the approved mask.

## What the current code actually does

| Path | Verified implementation and consequence |
| --- | --- |
| Depth relief | `genie3d_api/gen_runner.py:429` supplies the 512-square `formatted_image` to `apply_frontal_bas_relief`. `frontal_bas_relief.py:125` uses Depth Anything 3, with `process_res=518` and upper-bound resize, then bilinearly resizes depth back to the supplied image dimensions. It cannot recover source detail discarded before this call. |
| Depth blending | `_compute_boundary_falloff` already uses EDT plus smoothstep from alpha >127. `apply_frontal_bas_relief` normalizes all foreground depth, applies weights, and adds sampled displacement to mesh Z. It does not extract only high frequencies despite its docstring. |
| Depth registration | `_project_depth_onto_vertices` maps the front-vertex XY bounds to the entire image width/height, independently per axis. A padded image is therefore not registered using its actual subject crop. Front-face normal selection is not an occlusion/first-hit test. |
| Normal transplant | `gen_runner.py:455` supplies `formatted_image.convert('RGB')` to Marigold Normals. `geometry_transplant.py` integrates normals, subtracts a Gaussian low-pass (sigma 15), applies an image-rectangle feather, and offsets along vertex normals. It already has frequency separation, but does not receive the approved silhouette mask. Integer pixel lookup is used. |
| Visibility | Normal transplant tests normals Z >0.2 and the front half of mesh bounds. Depth relief tests positive Z-facing normals. These heuristics can affect hidden surfaces and assume a fixed front direction. |
| Mesh history | `Viewport3D.tsx:69` keeps an in-memory history of positions and indices. This does not demonstrate project persistence, full attribute preservation, or reopenable projection layers. |

The supplied report combines issues from two branches. Marigold depth plus raycasting is not the inspected depth-relief implementation. Both branches need source/transform provenance; simply passing a larger uncropped image to the current XY mapping would change registration and can misplace the face.

The depth wrapper's interpretation of near/far is documented by comments, not validated in this audit. Confirm the actual model output convention before depth replacement. Marigold normals resolution defaults were not audited here; `match_input_resolution=True` is an output-size request, not proof of high-frequency recovered detail.

## Refining the projection proposal

### Separate detail transfer from shape replacement

For the Pikachu/Batman example, retaining Hunyuan's broad shape and transferring missing facial relief is a sensible first mode. Replacing the entire local depth with a monocular estimate is a different, more aggressive mode and can flatten or distort the existing head.

In a declared projector coordinate system, use:

```text
z_new = z_base + weight * (z_target - z_base)

Detail mode:      z_target = z_base + strength * detail_residual
Replacement mode: z_target = aligned_reference_depth
```

These share a blend mechanism but have different targets. Detail mode intentionally adds only a bounded residual; additive displacement itself is not universally wrong. Removing low-frequency content reduces double-volume effects but does not guarantee semantically correct eyes, mouth or creases. Brightness edges may be paint, reflections or shadows rather than geometry.

Replacement needs registration, near/far convention, compatible depth units, scale/offset calibration and an anchoring region. Use linear camera/projector depth rather than raw nonlinear depth-buffer values. Under perspective, reconstruct on the corresponding projector ray; changing world Z alone is not equivalent. Relative monocular depth must not be treated as mesh-space metric depth without calibration. Marigold explicitly predicts affine-invariant depth: [Marigold paper](https://arxiv.org/abs/2312.02145).

### Keep the authoritative alpha separate from a projection weight

Derive an operation-local field, for example:

```text
weight = approved_coverage * stencil_coverage * boundary_falloff
         * front_visibility * facing_weight * strength_weight
```

Each factor has a distinct purpose; omit redundant factors when one already incorporates another. Compute distance/falloff on a derived stencil region, including holes, with transparent exterior padding when support touches image edges. Express falloff in normalized/projected units so changing map resolution does not change the apparent blend band. Do not erode or blur the saved selection to fix a relief seam.

Smoothstep is a good zero-slope endpoint function, but does not by itself guarantee seamless C1 geometry on a discrete mesh. Such a claim needs a smooth bounded target residual, a weight whose value and derivative vanish at the boundary, compatible sampling, and adequate topology. Pixel EDT values at inside boundary centers are generally positive; define the boundary convention explicitly. Normal culling thresholds also need a declared projector direction/sign; hard visibility changes can create their own discontinuities.

### Add real registration and visibility

Save source-to-crop, crop-to-working-map and projector-to-mesh transforms, pixel-center conventions and aspect ratio. Hunyuan framing metadata helps with coordinates but is not a recovered physical camera pose; generated geometry may differ from the photo, so allow local alignment.

Use the frontmost surface from the projector view (depth test or ray intersection), not just normal direction/front-half bounds. Limit displacement to the intended surface and use bounds or collision checks where necessary to avoid pushing the front through the back. Visibility should be evaluated consistently against the operation's reference mesh so interactive edits do not flicker between surfaces.

### Keep useful solvers; avoid guarantees based on age

Frankot-Chellappa, Poisson and related integration methods are not obsolete because of their dates. Their assumptions, boundary conditions, camera model and input quality determine suitability. A newer normal estimator still needs integration or another geometry constraint; normals are not inherently free of perspective/calibration errors.

Screened Poisson surface reconstruction solves a different 3D reconstruction problem from local 2D normal integration. Its screening term is a soft positional constraint, not an automatic hard lock on existing mesh boundary vertices. Explicit boundary constraints are needed for that guarantee. A local constrained heightfield solve may be a smaller change than reconstructing a whole surface: [Kazhdan and Hoppe, Screened Poisson](https://www.cs.jhu.edu/~misha/Fall13b/Papers/Kazhdan13.pdf).

Differentiable shading optimization is a later experiment: lighting/material ambiguity and repeated rendering/optimization make it a poor default for a minimal deterministic stencil stage. The deterministic portion can be map filtering, alignment, sampling and mesh modification. Learned depth/normal inference is a separate estimation stage; repeatable baking does not make the estimated geometry ground truth.

## Preview, bake, and reversible operations

GPU preview plus a committed bake fits the proposed user interaction. Treat 60–120 FPS as a benchmark target, not a promise. A vertex shader cannot create detail finer than the mesh tessellation, and moving vertices without updated preview normals can misrepresent the baked result.

Use the same reference mesh, projection, filtering, depth convention, visibility rule and falloff on preview and bake. CPU/GPU numerical results need tolerance-based parity tests, not assumed bitwise identity. On bake, update positions, normals, bounds, spatial acceleration structures and picking/export state. Subdivision changes topology; welded coincident vertices alone do not automatically repair T-junctions. Preserve full required attributes, including UV/material associations where present.

Keep the pre-operation mesh revision and a saved operation description. Bake commits a revision; it need not destroy the recipe. Toggling projection off returns to the appropriate base revision. Reapplying the same operation evaluates from that revision instead of repeatedly stacking displacement. Undo should restore geometry plus the operation state; redo should use saved maps/results rather than rerunning a neural estimator.

## Future project data contract (proposed, not implemented)

The eventual file format can be a directory or archive; choose packaging later. The minimum logical contents are:

- Versioned manifest with stable asset/revision IDs, relative references and coordinate conventions.
- Original image bytes plus canonical decoded-image metadata; approved mask snapshots or reconstructible revisions. Use lossless mask storage; retain soft alpha.
- Saved generated base mesh and subsequent mesh revisions with attributes. Save generation settings/model identifiers and seed when available, but do not depend on regeneration to reopen the project.
- Projection operation records: source/mask revision IDs, reference mesh ID, crop/projector transforms, detail/replacement mode, strength, filter/falloff settings, visibility policy, enabled state and order.
- Actual depth/normal/detail maps used for committed operations, stored losslessly at adequate precision. Save estimator/version/seed metadata for provenance; recipes alone cannot guarantee future identical model outputs.
- Derived Hunyuan inputs and preview caches, optional and disposable. Cache keys include source/mask revision, policy/model version and transforms.

Use atomic save/replace semantics and format migrations when implementing persistence. Decide separately how much undo history survives reopen, but preserve enough state to disable/re-edit projection without regenerating the base mesh. An earlier mask revision and the geometry generated from it remain linked; changing the mask invalidates dependent caches rather than silently redefining old operations.

## Updated staged recommendation

1. **KEEP** current selection and full source. **ADD** explicit source/mask revision and transform provenance to the design before implementing consumers. **CHANGE** the optimizer contract so its output is only a shape derivative; **REMOVE** any assumption that 512 is a global project resolution limit.
2. **CHANGE** Hunyuan preparation as described in the main audit. **KEEP** optional projection behavior during that isolated fix for regression control, but explicitly schedule replacing its shared `formatted_image` dependency. A future high-detail branch derives from original source/mask, never the Hunyuan canvas.
3. **ADD** source-aware ROI/map preparation and correct projection registration/visibility. **KEEP** learned inference separate and cache its results. Audit each estimator's effective resolution before increasing map sizes; DA3's current 518 request is another detail bottleneck. Validate filters, mapping and bounded displacement on synthetic meshes before a user-facing stencil.
4. **ADD** editable projector state, preview/bake parity, and reversible mesh revisions. Start with bounded detail transfer; expose calibrated replacement separately after testing. **REMOVE** rectangle-only feathering and heuristic visibility only when replacements pass tests. Keep the approved alpha unchanged throughout.
5. **ADD** project persistence using those same asset/revision records, rather than serializing temporary UI objects or reduced images. No new general-purpose optimizer framework is needed.

This follow-up changes the long-term priority of canonical asset separation from optional to required. It does not authorize application implementation. Source inspection only; no inferred detail-quality, watertightness, performance or seamlessness guarantee.
