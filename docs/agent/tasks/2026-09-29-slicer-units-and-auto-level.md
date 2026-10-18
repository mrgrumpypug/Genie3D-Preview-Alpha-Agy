# 2026-09-29-slicer-units-and-auto-level — Auto-level build plate alignment & independent slicer units

- Status: active
- Updated: 2026-09-29T12:41:00Z
- Owner: Antigravity IDE Agent
- Goal and acceptance checks:
  1. Fix "Auto-level bed still doesn't work so much": Replace the over-permissive convex hull facet alignment (`dot_down > 0.6`, which incorrectly pivoted organic models like the pug 23 degrees backwards onto its rump/tail) with tight near-vertical support alignment (`dot_down >= 0.985`, ~10°), preserving natural upright pose when no flat base exists, grounding lowest points to Z=0 and centering XY. Align `handleAutoLevel` in `Viewport3D.tsx` to match.
  2. Fix "Change the units when we are sending it to slicer because it sends too large of an object, so it could be different when we are directly sending to slicer": Add independent `slicerUnits` ('cm' | 'mm' | 'm' | 'in', default 'cm') in `useProjectStore.ts` and `SendToSlicerPane.tsx`, allowing slicer export to scale normalized ~2.0 unit models to ~100–200 mm build plate dimensions without triggering Creality Print / Bambu Studio "Object too large" warnings.
- Authorized scope and exclusions:
  - Scope: `genie3d_api/export_service.py`, `genie3d-app/src/components/Viewport3D.tsx`, `genie3d-app/src/store/useProjectStore.ts`, `genie3d-app/src/features/save-export/panes/SendToSlicerPane.tsx`, `genie3d-app/src/features/save-export/SaveExportHub.tsx`.
  - Exclusions: Do not alter model reconstruction algorithms, image segmentation models, or unrelated git commits.
- Files owned / potentially shared:
  - `genie3d_api/export_service.py`
  - `genie3d-app/src/components/Viewport3D.tsx`
  - `genie3d-app/src/store/useProjectStore.ts`
  - `genie3d-app/src/features/save-export/panes/SendToSlicerPane.tsx`
  - `genie3d-app/src/features/save-export/SaveExportHub.tsx`
- Starting baseline:
  - Branch `recovery/test-tree-candidate-3`

## Checkpoints
- Checkpoint 1 (Investigation): Verified that Hunyuan meshes have extents ~[1.0, 1.4, 2.0]. When `exportUnits` is 'mm', scaling by 1000 produced 2000 mm (2 meter) tall STLs/3MFs, causing Creality Print to warn "Object too large". When scaled with 'cm' (100.0), extents become ~124×146×200 mm, fitting comfortably on a 220×220 mm bed. Verified that `auto_level_to_bed` had `dot_down > 0.6` which selected a hull bridge face between rump and paws, tilting the pug backward by 23.2 degrees.
- Checkpoint 2 (Implementation):
  - Updated `auto_level_to_bed` in `genie3d_api/export_service.py` with tight near-vertical threshold `dot_down >= 0.985` (~10° tilt limit) and `dot ** 8` weighting. Verified on `black_plushie_toy_pug.genie3d` that the pug remains upright on all 4 paws with Z grounded at 0.0 (extents: `[0.969, 1.424, 1.994]`, bounds Z: `[0.0, 1.994]`).
  - Aligned `handleAutoLevel` in `genie3d-app/src/components/Viewport3D.tsx` to sample bottom 15% and require `dot >= 0.985`.
  - Added independent `slicerUnits` ('cm' default) in `useProjectStore.ts` and `SendToSlicerPane.tsx`, updated `runExport` to accept `overrideUnits`, and updated `SaveExportHub.tsx` to pass `state.slicerUnits` during slicer launch.
  - Added unit test in `real-export.test.mjs` verifying that `slicerUnits` defaults to 'cm' while `exportUnits` defaults to 'mm', and `overrideUnits` is sent in FormData.

## Validation
- Python export & grounding tests (`python tests/test_real_export.py`): Passed (3 tests).
- Python project library tests (`python tests/test_project_library.py`): Passed (6 tests).
- Frontend tests (`node --test tests/real-export.test.mjs tests/slicer-preferences.test.mjs tests/project-library.test.mjs tests/generation-history.test.mjs`): Passed (25 tests).
- Frontend build (`npm run build`): Clean build (0 errors).

## Handoff / completion
- Status: complete
- Both user requests resolved:
  1. Auto-level bed now keeps organic and upright models in their natural upright pose, grounding lowest points to Z=0 and centering XY, rather than pivoting onto tilted rear/side hull facets.
  2. Sending to slicer now uses independent `slicerUnits` defaulting to 'cm' (with a dedicated Scale units dropdown in the pane), scaling models to fit standard print beds (e.g. 220×220 mm) without oversized model warnings.

