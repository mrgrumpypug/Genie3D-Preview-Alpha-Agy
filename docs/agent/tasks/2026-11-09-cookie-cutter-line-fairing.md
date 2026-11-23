# 2026-11-09-cookie-cutter-line-fairing — Remove remaining detail wiggles

- Status: complete
- Owner: Codex /root
- Updated: 2026-11-09 Europe/Prague
- Objective: Cleaner eye/cuff/button curves and straight runs from the supplied cartoon, with measured source fidelity and preserved intentional corners/endpoints/loops.
- Scope: CPU centerline fitting and focused curve sampling if needed; cutter trace tests, diagnostics and maintained docs. Preserve auto-fit, project persistence, active shared stage/navigation work and source images. No model lifecycle, backend/native restart, schema redesign or unrelated UI changes.
- Baseline: main, extensive pre-existing modifications retained. Read mandatory/workflow/shared handoff/updates/current state/index and relevant trace/curve/editor sources. Prior fitting source checkpoint e8688df7dd7faa03a5d09f18bcb2b6800f7cdcf9; newer titlebar stages checkpoint c0557506f452e18dd3aeb63198b0e5e4edbc93eb retained. Latest screenshot still shows local curvature bumps after initial raster cleanup.

## Evidence / approach

- Current CPU code smooths only a few raster pixels and uses1px polygon approximation; frontend then interpolates every residual anchor. This preserves centerline noise and variable anchor spacing rather than fitting the broader intended stroke.
- Inspect actual source centerlines. Implement bounded stroke fairing/fitting with corner/end constraints, compare actual rendered curves and source deviation, and retain all meaningful strokes. Keep outline/print-scale and project/history contracts intact.

## Validation

- Added pure detail fairing module: bending-energy minimization on equal arc-length samples with exact endpoint/corner constraints; validated oval/near-oval fitting preserves loop winding and open endpoint gaps. Two-sided geometric2pixel bound falls back to the prior bounded approximation for unsupported paths. Outline fitter/schema/print fitting/stage code retained.
- PASS15initial CPU/fairing tests: straight noisy runs, ripple reduction while retaining broad curvature, exact endpoints/large corners/rectangle, closed ovals and real oval endpoint gaps, existing source alpha/direct AI admission. Actual source retains93strokes and identical241outline controls. Detail controls549versus379: regular spacing rather than fewer-point optimization.
- Actual production cubic curve comparison at0.8strength PASS maximum1.5520868source-pixel deviation; side-by-side full/eye/cuff-button artifacts output/verification/cutter-fairing-compare-20261109-c, visually inspected. Independent actual all3mode STL/3MF PASS closed/connected/oriented/mm/bed, scale/volume, no repair: output/verification/cutter-fairing-export-20261109-a.
- Isolated real project browser test now uses the new published cutter-stage callback for preview in its optional trace-image path, replacing stale tab selectors. Product stage source is untouched.
- PASS35final backend tests: fairing/trace/project/transfer/library. Actual isolated browser→CPU route→worker preview→project save/reopen PASS7groups/0page errors in output/verification/cutter-fairing-project-20261109-a. Real cartoon direct trace retains93strokes; inference explicitly disabled. Its verified Cartoon.genie3d retains source images/settings and cleaned controls.
- Actual direct trace0.706s in a local CPU check. No frontend product file/dependency/schema/model change, so no frontend rebuild was needed; production curve rendering and WASM/3MF exports exercised by diagnostics. Private source/geometry artifacts retained locally, no original overwrite.
- Final source/changelog/contract/STATE reviewed. Context audit retains broad existing fingerprint/index drift, no refresh; exact final check recorded separately. Physical native/print acceptance unrun.

## Recovery / next action

- Implementation and verification complete. All owned browser/server/Python/export/test processes exited; active app/backend retained. Backend normal restart/reload is required for newly traced details to use this Python code; Prepare details rebuilds from the original reference with Undo available. Existing saved geometry is not silently rewritten. Guardian checkpoint follows, preserving newer titlebar/stage work.

## Completion

Residual short-scale centerline noise is faired before interpolation, supported oval forms are regularized and straight runs simplified within bounded source error. Same93strokes and exact outer outline retained; actual production cubic maximum source deviation1.5521pixels verified, alongside visual before/after comparisons. Project/native-format paths, automatic print fit and stage navigation remain intact. This improves the supplied cartoon and tested synthetic curves; arbitrary raster interpretation and physical printing remain unqualified.

- Final context audit exit1: broad source fingerprint/index drift, no refresh. Scoped source diff check passed; existing unrelated state retained.
- Guardian checkpoint7392c53e63256d9ac3150be5baec5ba978902b62 at refs/autosave/cutter-fairing-20261109, based on latest titlebar-stages-final checkpoint; successful reference update verified. HEAD/shared index unchanged.
