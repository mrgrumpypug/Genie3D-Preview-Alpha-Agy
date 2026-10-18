# Smooth brush repair plan

Status: proposed, 2026-09-15. The current Smooth algorithm has not been replaced by this eraser patch.

## What the source does now

`genie3d-app/src/components/Viewport3D.tsx`, `smoothAt`, moves each selected vertex toward the average of its indexed neighbors, writing into the same position array it reads. Later vertices see earlier edits. The weight is `(1 - t*t)^2 * 0.45 * brushStrength` per dab. `handlePointerMove` adds dabs on pointer events, including small movements, so event count changes the amount of deformation. Radius uses only the world scale X component. Selection is a Euclidean ball, which can include the opposite side of a thin feature. Adjacency follows render indices, including splits at UV/material seams. Normals are updated at stroke completion.

These mechanisms plausibly explain the reported shrinkage and chewing-gum feel; the user's mesh has not been reproduced locally. Keeping triangle indices unchanged alone does not guarantee no folds or self-intersections.

## Implementation order

1. **Deterministic sampling and snapshots.** Extract a CPU smoothing kernel with separate input/output positions per pass. Resample strokes by screen/world brush distance; cap time-based stationary application explicitly. One drag remains one undo; Escape restores all attributes. Test equal paths at different event rates and reversed vertex ordering.
2. **Constrain where polishing acts.** Start from the picked triangle and grow a connected surface patch by surface distance, with front-facing and crease constraints. Use a world-space metric under nonuniform transforms. Couple duplicate render vertices only when they represent the same topological seam; never weld separate nearby sheets just by distance. Preserve UVs, material groups and locked patch boundaries.
3. **Reduce shrinkage, rather than merely lower strength.** Prototype a paired smoothing/compensation pass with gentle normal-direction displacement and a per-stroke displacement budget. Compare against the current neighbor averaging on a noisy sphere, thin ear/tail, sharp rim, seam-split textured model and an eraser cavity. Freeze the original stroke surface for constraints. Clamp or reject steps that invert incident faces; validate the result before commit. Do not claim global volume preservation from a local compensation heuristic.
4. **Give immediate, honest feedback.** Refresh normals on a throttled preview, keep the same screen-size and surface targeting conventions as the eraser, and label strength as polishing amount. Keep a developer switch between old Smooth and the candidate until comparison passes. Separate intentional flattening into another future tool.

## Proposed acceptance gates

- A repeatable stroke reduces measured high-frequency surface roughness without visible sagging or collapse of a thin ear/tail.
- Same resampled stroke at 30/60/240 input events per second differs by less than 1% of brush radius in maximum displacement.
- Proposed starting shape budget: less than 0.5% closed-sphere volume drift and less than 2% local thin-feature thickness loss for the standard ten-stroke fixture; tune these explicit targets with visual review, not hidden iteration counts.
- Vertices outside the connected patch and locked boundaries remain unchanged. No new open seams, inverted incident triangles, UV loss or material reassignment.
- Cancellation, undo/redo, and a stroke after Fluid erasure restore/modify the correct geometry and rebuild adjacency.
- Measure UI frame cost and preview latency on 50k/200k/1M triangles. Move work to a worker when measurements justify it; do not block the pointer while computing.

First implementation slice: extract snapshot-based kernel and event-independent stroke sampling, establish the shape/volume/thickness regression fixtures, then add the compensation candidate behind the developer switch. The current Smooth behavior remains available until the candidate is evaluated.
