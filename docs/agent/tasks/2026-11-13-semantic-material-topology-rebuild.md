# Task: Semantic Material Classification, True-Color Synthesis & 3D Material Topology Rebuilding

- **Date**: 2026-11-13
- **Owner**: Swarm (`backend-topology`, `frontend-materials`, coordinator)
- **Status**: Completed

## Objective
Upgrade the experimental **Semantic Materials** and **Rebuild materials** workflow from speckled, unclassified 2D UV texture baking (`unclassified` `Reconstructed_Surface` with Hunyuan multiview flecks) into AI-assisted semantic material classification (`fur`, `metal`, `painted_metal`, `plastic`, `glass`, `rubber`, `wood`, `fabric`, `skin`), illumination-clean reference color extraction + fleck-free procedural PBR synthesis, and 3D mesh topology rebuilding (crease-aligned material boundary fairing, volume-preserving Taubin surface fairing for hard/smooth materials, and 3D normal-aligned micro-relief for fur/fabric/wood/rubber).

## Files in Scope
### Backend (`backend-topology`)
- `genie3d_api/materials/topology_rebuilder.py` (new, 963 lines)
- `genie3d_api/materials/reconstruction.py` (783 lines)
- `genie3d_api/materials/reconstruction_provider.py`
- `genie3d_api/materials/material_seg3d_provider.py` (828 lines)
- `genie3d_api/materials/routes.py`
- `genie3d_api/materials/jobs.py`
- `tests/test_material_reconstruction.py` (955 lines)

### Frontend (`frontend-materials`)
- `genie3d-app/src/features/materials/materialClient.ts` (147 lines)
- `genie3d-app/src/features/materials/MaterialEditor.tsx` (368 lines)
- `genie3d-app/src/features/materials/materials.css` (31 lines)
- `genie3d-app/src/components/Viewport3D.tsx`
- `genie3d-app/src/components/SettingsTipPopup.tsx`
- `genie3d-app/tests/dual-material-intelligence.test.mjs` (154 lines)

### Documentation & Snapshots (Coordinator)
- `docs/agent/tasks/2026-11-13-semantic-material-topology-rebuild.md`
- `docs/agent/MATERIAL_PIPELINE.md`
- `docs/agent/STATE.md`
- `CHANGELOG.md`
- `AGENT_UPDATES.md`

## Verification Checklist
- [x] `.\venv\Scripts\python.exe -m unittest tests.test_material_reconstruction tests.test_material_runtime tests.test_dual_material_intelligence tests.test_fusion_routes -v` -> `Ran 68 tests in 26.026s` (`OK`, exit code `0`)
- [x] `node --test --test-isolation=none genie3d-app/tests/dual-material-intelligence.test.mjs genie3d-app/tests/material-readiness.test.mjs` -> `tests 7`, `pass 7`, `fail 0` (exit code `0`)
- [x] `npm run build --prefix genie3d-app` (`tsc -b && vite build`) -> exit code `0`, built in `1.38s` (`1187 modules transformed`)
- [x] `node scripts/diagnostics/material_editor_verify.mjs output/verification/material-editor-semantic-20261113-final` -> exit code `0`, `{"status":"passed","fixture_only":true,"errors":[]}` (all 7 check groups `true`; `editor-desktop.png` and `editor-narrow.png` inspected)
- [ ] Live GPU inference on a new photo in the running desktop app was not executed in this session and remains pending user runtime acceptance.

Note: Post-work Git Guardian snapshot (`scripts/git-safety/snapshot.ps1 -Reason "post-semantic-material-topology"`) is executed immediately after finalizing this task record and companion documentation.
