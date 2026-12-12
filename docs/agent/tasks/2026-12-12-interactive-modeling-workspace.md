# Task: Interactive Modeling Workspace (3D Viewport + SDF + Native Geometry)

- **Date:** 2026-12-12
- **Owner:** arch-lead (Integration Lead & Canonical Modeling Core)
- **Status:** Complete (Verified by `@qa-verifier` & `agent_context.py check`)

## Objective
Unify Genie3D's Single and Batch 3D edit viewports around a canonical modeling core (`types.ts`, `useModelingStore.ts`, `geometryAdapter.ts`, `scenePersistence.ts`), floating tool rail (`FloatingToolRail.tsx`), full-width contextual bar (`ModelingContextBar.tsx`), R3F scene/sculpt/plane-cut controllers, native Rust SDF & geometry modules (`modeling_sdf.rs`, `modeling_geom.rs`), and Workflow B ("New Empty 3D Scene" without AI inference).

## Allowed Scope
- `genie3d-app/src/features/modeling/types.ts`
- `genie3d-app/src/features/modeling/useModelingStore.ts`
- `genie3d-app/src/features/modeling/geometryAdapter.ts`
- `genie3d-app/src/features/modeling/scenePersistence.ts`
- `genie3d-app/src/components/Viewport3D.tsx`
- `genie3d-app/src/App.tsx`
- `genie3d-app/src-tauri/Cargo.toml`
- `genie3d-app/src-tauri/src/lib.rs`
- `THIRD_PARTY_NOTICES.md`
- `docs/agent/tasks/2026-12-12-interactive-modeling-workspace.md`

## Decisions
1. Canonical session state keyed by `sessionId` (`activeMeshId`, batch item ID, or `'scratch-scene'`).
2. Non-destructive `imported_mesh` preservation: original AI model is never mutated destructively; Booleans/SDF/cuts hide the source and emit a new `sdf_blend` or `boolean_result` node with `uvsInvalidated` metadata.
3. Unified Undo/Redo history stack (`MAX_UNDO_ENTRIES = 40`) with explicit buffer release on eviction and `SculptHistoryBridge` delegation for `sculptRef` strokes.
4. `GeometryAdapter` dispatches to Tauri Rust commands (`sdf_evaluate_mesh`, `sdf_preview_combine`, `geom_boolean_op`, `geom_plane_cut`, `geom_validate_mesh`, `geom_repair_mesh`) when `__TAURI_INTERNALS__` is present, with monotonic per-channel cancellation tokens and dynamic imports for browser fallbacks (`sdfEngine`, `booleanEngine`, `repairEngine`).

## Test Evidence
- `npm run build` (`tsc -b && vite build`) in `genie3d-app/`: passed (exit 0).
- `npm run lint` (`oxlint`) in `genie3d-app/`: passed (exit 0, 0 errors).
- `node --test tests/modeling-workspace.test.mjs tests/batch-review.test.mjs tests/stage-navigation.test.mjs tests/fluid-eraser.test.mjs`: 58 passed, 0 failed, 0 skipped.
- `cargo check` and `cargo test` in `genie3d-app/src-tauri/`: 51 passed, 0 failed, 1 ignored (`slicer_manager::tests::local_detection`), including 4 `modeling_sdf::tests` and 4 `modeling_geom::tests`.
- Playwright E2E (`scripts/diagnostics/modeling_workspace_verify.mjs`): 11/11 checks passed (`pageErrors: []`) after fixing `SCRATCH_SCENE_ID` exemption in `App.tsx:700-708`.
- `python scripts/agent_context.py check`: `PASS: 587 source fingerprints, generated index, local document links, entry budget.`

## Next Action
None — ready for user review and Git Guardian logical commit.
