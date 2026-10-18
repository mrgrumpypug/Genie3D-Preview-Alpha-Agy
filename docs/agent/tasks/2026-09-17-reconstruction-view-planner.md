# 2026-09-17-reconstruction-view-planner — Reconstruction-Optimized 2D Proposal Stage

- Status: complete
- Updated: 2026-09-17T02:45:00Z
- Owner: Antigravity IDE Agent
- Goal and acceptance checks:
  - Add a lightweight, model-agnostic ReconstructionViewPlanner stage prior to 2D concept generation.
  - Automatically identify geometric object categories (vehicle/elongated, humanoid/articulated, quadruped/creature, rotational, thin/planar, front-dominant, irregular organic/sculptural, or generic fallback).
  - Explicit user camera instructions override automatic recommendations.
  - Produce a structured ReconstructionViewPlan (yaw, pitch, roll, framing, projection, lighting, background, rationale tags).
  - Model-agnostic backend adapters translate the plan into positive composition prompts and context-aware negative prompts (e.g. Sana, FLUX).
  - Zero permanent VRAM overhead, no heavy AI vision model required.
  - Feature toggle for A/B testing (reconstruction_view_optimizer=true/false).
  - Record view plan metadata with concept iterations and serialized project files.
  - Downstream segmentation / Hunyuan optimizer remains intact.
  - Comprehensive unit test suite for planner heuristics, overrides, ranges, and adapter output.
- Authorized scope and exclusions:
  - Scope: `genie3d_api/reconstruction_planner/`, `genie3d_api/concept_generator.py`, `genie3d_api/orchestrator/model_orchestrator.py`, `genie3d_api/server.py`, `genie3d_api/project_service.py`, `genie3d-app/src/store/useProjectStore.ts`, `genie3d-app/src/components/DropZone.tsx`, `tests/test_reconstruction_planner.py`.
  - Exclusions: No rewriting of the Hunyuan3D pipeline, no modification of model weights, no heavy AI vision models, no changes to slicer export logic.
- Files owned / potentially shared:
  - New: `genie3d_api/reconstruction_planner/` (`__init__.py`, `data_model.py`, `classifier.py`, `config.py`, `prompt_adapter.py`, `planner.py`), `tests/test_reconstruction_planner.py`, `tests/test_api_reconstruction_view.py`.
  - Shared/Modified: `genie3d_api/concept_generator.py`, `genie3d_api/orchestrator/model_orchestrator.py`, `genie3d_api/server.py`, `genie3d_api/project_service.py`, `genie3d-app/src/store/useProjectStore.ts`, `genie3d-app/src/components/DropZone.tsx`, `genie3d-app/src/App.tsx`, `genie3d-app/src/components/SegmentView.tsx`.
- Starting baseline: Git source baseline on `main`.

## Checkpoints

- 2026-09-17: Completed Phase 0 Architecture Audit of current Genie3D pipeline, model orchestrator, concept generator, project store, and project service.
- 2026-09-17: Created Implementation Plan artifact for user review and obtained user approval.
- 2026-09-17: Implemented `genie3d_api/reconstruction_planner/` package (data model, config with canonical defaults, zero-VRAM geometric classifier, user camera intent parser, and Sana / FLUX prompt adapters).
- 2026-09-17: Created and verified unit test suite `tests/test_reconstruction_planner.py` (5 test suites passed).
- 2026-09-17: Integrated planner into `ModelOrchestrator.generate_reference_image` and `concept_generator.py` with backward-compatible tuple return types `ReferenceImageResult` and `ConceptResult`.
- 2026-09-17: Updated `/text2image` endpoint in `server.py` to accept `view_mode` and `enable_view_optimizer` and return `view_plan` in JSON response.
- 2026-09-17: Updated `ProjectService.save_project` to persist `view_plan` metadata in `project.json`. Verified `tests/test_project_container.py` passed.
- 2026-09-17: Updated frontend `useProjectStore`, `App.tsx`, and `SegmentView.tsx` to store and pass reconstruction view plans.
- 2026-09-17: Added "3D View" toggle and view mode selector in `DropZone.tsx` matching Genie3D's dark UI aesthetic.
- 2026-09-17: Created integration test `tests/test_api_reconstruction_view.py` (all tests passed).
- 2026-09-17: Verified frontend TypeScript compiles with zero errors (`npx tsc --noEmit`).

## Validation

- `python tests/test_reconstruction_planner.py`: passed (geometric classification, explicit user intent priority, context-aware negative prompts, Sana/FLUX adapters, serialization).
- `python tests/test_api_reconstruction_view.py`: passed (auto 3D view, explicit user override, disabled optimizer).
- `python tests/test_project_container.py`: passed (manifest creation, save/load, atomic overwrite, raw bytes, export geometry).
- `python tests/test_api_endpoints.py`: passed (prewarm, tier1 proposal, tier2 cropped).
- `npx tsc --noEmit` in `genie3d-app`: passed (zero errors).

## Recovery / next action

- Task complete. Ready for user testing or mesh quality comparisons.
