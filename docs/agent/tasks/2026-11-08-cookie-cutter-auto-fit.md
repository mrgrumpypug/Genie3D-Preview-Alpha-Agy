# 2026-11-08-cookie-cutter-auto-fit — Automatic printable wall/detail fitting

- Status: complete
- Owner: Codex /root
- Updated: 2026-11-08
- Objective: Replace narrow-feature export gridlock with automatic wall merging/detail fitting and visible, specific correction feedback. Preserve editable design and dimensions; preview/export share the resulting solid.
- Acceptance: narrow exterior gaps export closed/connected mm geometry; near-wall impressions connect/trim automatically; affected areas/strokes are identified; ordinary cutters/curves/stamps, saved projects and undo remain compatible. Truly invalid outlines/settings still fail clearly.
- Scope/files: cutter geometry/worker, editor adjustment overlays, workspace feedback, CPU cartoon tracing and direct-drawing admission, focused real WASM/browser/export checks and maintained docs. No model lifecycle changes, native restart or original asset overwrite.
- Baseline: main; extensive dirty/untracked work retained, latest source checkpoint56ff6c4c64b8b228869d2539faa139b28c1f6891. Read mandatory/workflow/handoff/updates/STATE/INDEX and actual geometry/editor/test source. Overview packet exceeds24k (124211chars); selective reads used.

## Evidence and decisions

- The screenshot warning comes from `ring().numContour() !== 2` after outward offsets close exterior notches. It describes the outer silhouette, not blue impression line thickness. Existing `checkFacingWalls` also rejects long narrow exterior gaps before building. Existing detail geometry already unions overlapping strokes but clips all strokes0.7mm away from the wall.
- Plan: allow/fill outward offset pockets and union facing walls without moving the cookie boundary; fit combined ridges to the cavity/wall, retain stamp clearance, remove unsupported exterior detail fragments. Return localized correction data for both SVG editors and a specific nonblocking receipt. Keep exact manifold status/component/triangle checks and editable source unchanged.
- User follow-up requests cleaner cartoon details: inspect color thresholding, raster skeleton noise/spurs and curve anchor placement; prefer direct tracing for demonstrably clean flat drawings rather than generative redrawing. Existing trace blindly thresholds grayscale at512px, keeps skeleton junction fragmentation and fits1px RDP chains before80percent interpolation. Improvements require measured line fidelity/corner/loop tests; no inference run needed.

## Validation

- PASS54final frontend geometry/history/project/meaningful-save/library checks, including automatic narrow notches/pockets at several scales, near-wall joining/trimming/outside omission and source immutability. PASS30backend cutter tracing/project/import/library unittest checks, including noisy straight-line reduction, true-corner preservation, color-fill rejection, transparent-source outline independence and direct/generated admission separation. No models invoked.
- Located actual supplied cartoon in local Downloads (original retained). Initial direct trace116strokes/470anchors; cleanup initially83/325 but visual review caught ink-based silhouette intrusion around eyes. Preserved input alpha independently of detail ink; final direct trace93/379 with241outline points, actual contours retained. Do not treat reduced counts alone as fidelity proof.
- Actual final source trace exports all3modes as STL/3MF. Independent trimesh/XML checks PASS closed/connected/oriented/mm/Z0 and volume/dimensions in output/verification/cutter-autofit-export-20261108-e. Earlier stamp failure retained:0.1546mm3 detached island after inward offset; now only bounded tiny slivers (<1mm2 each and total<0.5percent footprint) can be omitted with receipt/overlay. Larger disconnections still fail validation.
- Earlier b export independently passed before alpha-outline preservation. Final alpha c/d revealed two zero-area STL triangles and4-incidence welded edges near a ridge/wall tangent at Z2, despite Manifold status/component success. Increasing simplification tolerance did not fix it and was reverted. Real ridge/wall overlap by half the thinner edge/wall width fixes the cause; final e independently passes without export repair or weakened criteria. c/d retained.
- Full existing browser-a PASS8groups/0errors including auto-fit notch STL availability, visible amber markers and source JSON unchanged. Final real project/browser-b PASS7groups/0errors incl actual supplied cartoon direct route (inference disabled), all93editable strokes, valid fitted worker preview and project save/reopen. Visually inspected initial cartoon2D/3D, final alpha source preview and auto-fit wall screenshots; final browser screenshots follow.
- Final TypeScript/Vite build and scoped lint PASS (existing manifold/chunk warnings). Context audit FAIL1 for broad existing/intentional fingerprints and stale generated index; no broad refresh. Maintained contract/architecture/STATE/changelog updated. No native/backend restart, real AI run, source-image overwrite or physical print acceptance.

## Recovery / next action

- Feature complete; no owned inference/browser/server/build process remains after final audit. Existing backend must load updated Python tracing code on normal restart. Existing drawing can be rebuilt with Prepare details from its original reference; this is an undoable replacement. Print fitting itself is derived from the current controls and never overwrites source points. Guardian private-index source checkpoint follows.

## Completion

Narrow-feature export gridlock is replaced by automatic wall fusion/detail fitting with localized amber feedback. Flat cartoons use direct tracing with separate alpha silhouette/color-aware ink and cleaned centerlines; photos retain the existing model route. Invalid crossing curves/settings and substantial unsupported disconnections still fail explicit solid checks. Actual supplied cartoon geometry/export/project roundtrip is verified; arbitrary image interpretation and physical print quality remain unqualified.

- Guardian checkpoint e8688df7dd7faa03a5d09f18bcb2b6800f7cdcf9 at refs/autosave/cutter-autofit-20261108, based on prior native-project checkpoint; ref update verified successful. HEAD/shared index unchanged. Final alpha browser screenshots inspected: source silhouette/eye interior separation and cleaner cuff/body details retained.
