# 2026-09-30-unordered-multiphoto-reconstruction — Replace Hunyuan3D 2MV with unordered multi-photo mesh reconstruction

- Status: implemented; user car/native acceptance pending
- Updated: 2026-09-30T18:22:55+02:00
- Owner: Codex `/root`
- Goal and acceptance checks: Remove only the Hunyuan3D 2MV integration and its verified app-owned model files while preserving Hunyuan3D 2.1 single-image generation. Select the strongest commercially usable local reconstruction candidate, beginning with VGGT-1B-Commercial and evaluating at most one alternative if necessary. Implement the smallest 2–20+ unordered-photo path that estimates cameras/geometry automatically, produces an actual mesh, and hands that mesh to Genie3D's existing load/process/export pipeline. Validate with reproducible diagnostics covering inputs, model/disk size, VRAM/RAM, duration, mesh counts, and pipeline handoff.
- Authorized scope and exclusions: Multi-image frontend intake/routing; reconstruction adapter/orchestration, lifecycle, diagnostics, manifests/configuration; focused tests; relevant maintained docs; exact verified deletion of 2MV-only downloaded weights. Preserve ordinary Hunyuan3D 2.1 single-image behavior and shared components. No unrelated UI/architecture redesign, destructive Git recovery, or integration of a collection of experimental models.
- Files owned / potentially shared: `genie3d-app/src/components/MultiImageInput.tsx`, multi-image helpers/tests, `genie3d-app/src/App.tsx`, `genie3d_api/server.py`, `genie3d_api/gen_runner.py`, reconstruction/orchestrator modules and manifests discovered during audit, focused tests, `docs/agent/{STATE,ARCHITECTURE,DECISIONS}.md`, `CHANGELOG.md`. These files already contain pre-existing edits and must be re-read immediately before any change.
- Starting baseline: branch `recovery/test-tree-candidate-3`, HEAD `354be0e` (`baseline/tree3-combined-verified`). Working tree contains extensive pre-existing modified and untracked work recorded by `git status --short --branch` at task start; it will be preserved in the requested pre-integration checkpoint rather than cleaned or rewritten.

## Checkpoints

- 2026-09-30T15:24:58Z — Read `MANDATORY.md`, `AGENTS.md`, current state/index, and the complete `genie-task` workflow. Confirmed only the root `AGENTS.md` was found in accessible repository paths. No integration or model files modified or deleted. Next: create a Git Guardian checkpoint of the exact starting worktree, then inspect narrow backend/frontend/model paths.
- 2026-09-30T16:00:00+02:00 — Preserved the exact pre-integration worktree as Git commit `675c6e6` (`checkpoint: preserve pre-multiphoto reconstruction state`) through `scripts/git-safety/git-safe.ps1`. No reset, restore, clean, or overwrite recovery command was used.
- 2026-09-30T16:35:00+02:00 — Evaluated the official VGGT-1B-Commercial checkpoint first. Its arbitrary-view camera/depth/point outputs fit the problem and its commercial checkpoint is permitted under Meta's VGGT commercial license/AUP, but the 5.03 GB Hugging Face repository is gated and returned HTTP 403 for this machine at pinned revision `ebb29a532abe92960eeb6903a5530f16990ef4ab`. No noncommercial VGGT weights were used.
- 2026-09-30T16:50:00+02:00 — Evaluated one alternative only: official Depth Anything 3 Base at pinned revision `f4a6c9b3c95e41c82048423d3493a81ec3fa810e`. Selected it because its Apache-2.0 license permits commercial use/redistribution, the ungated checkpoint is 541,518,028 bytes, it estimates cameras plus consistent multi-view depth from arbitrary visual inputs, and it fits the target laptop materially better than the gated 5.03 GB VGGT checkpoint.
- 2026-09-30T17:45:00+02:00 — Replaced the 2mv route, manifest, runtime registration, canonical labels, and UI assumptions with a 2–20 unordered-photo DA3 route. The adapter unloads DA3 before CPU fusion, converts masked/confident world points into a required watertight triangle mesh, reload-verifies the GLB, and records resource/geometry diagnostics. Ordinary Hunyuan3D 2.1 single-image routing remains intact.
- 2026-09-30T17:55:00+02:00 — Verified `C:\Genie3D_TREE3_TEST\models\weights\hunyuan3d-2mv` as the exact app-owned target (15 files, 9,856,797,318 bytes), separately verified `C:\Genie3D hunyuan v2.1\Hunyuan3D-weights` exists, then deleted only the former. Post-check: 2mv path absent, shared single-image path present. Removed the 2mv and obsolete VGGT-Omega manifests without touching shared Hunyuan components.
- 2026-09-30T18:15:00+02:00 — RTX 4060 Laptop diagnostic with two unordered 504 px official DA3 example views and voxel resolution 128 produced `output/verification/multiphoto/da3-soh-2view-128.glb`: 28,273 vertices, 58,354 faces, watertight, 6.39 seconds, 1,113.7 MiB peak allocated VRAM, 12.1 MiB allocated after model release, and 1,754.0 MiB peak process RAM. Existing `ExportService` converted the same GLB to a 2.78 MiB watertight STL in 2.89 seconds with identical counts.
- 2026-09-30T18:30:00+02:00 — Created the tested implementation checkpoint through Git Guardian as commit `75d81ee` (`feat: replace 2mv with unordered photo mesh reconstruction`).

## Validation

- Passed: complete Python discovery `venv\Scripts\python.exe -m unittest discover -s tests -p test_*.py` (57 tests), plus the focused reconstruction/lock/registry/DA3 set (12 tests). The broad suite required running outside the managed sandbox because its established `TemporaryDirectory` tests write to Windows temp paths.
- Passed: `node --test --test-isolation=none` in `genie3d-app` (56 tests).
- Passed: `npm run lint` with warnings only; no lint errors. Warnings are the existing broad React hook/ref/fast-refresh set, plus two unused catch parameters in the modified settings hook.
- Passed: `npm run build` production frontend build outside the managed sandbox because TypeScript writes incremental metadata under `node_modules/.tmp`; Vite reported only its existing chunk-size and browser externalization warnings.
- Passed: real CUDA DA3 inference, camera/depth output, watertight GLB extraction/reload, explicit post-model GPU release measurement, and existing STL exporter handoff described above.
- Passed: residual active-code scan found no `Hunyuan3D-2mv`, `hunyuan-mv`, `canonical_paths`, `vggt-omega`, or canonical-camera references in `genie3d_api`, active React source, manifests, scripts, or tests.
- Failed: `python scripts/agent_context.py packet --topic overview` exceeded its 24,000-character output limit; use narrower backend/frontend packets.
- Not run: the user's car-photo set was not available; native desktop drag/drop acceptance and a 20-photo peak-memory run remain unverified. The Tauri/Rust desktop build was not rerun because no Rust files changed.

## Recovery / next action

Run the final context refresh/check and create a logical Git Guardian checkpoint. For user acceptance, restart the backend, drag 2–20 overlapping car cutouts/photos in arbitrary order, generate, inspect shape quality in the viewport, then export STL/3MF. Add views when a surface is missing; ordinary single-image generation remains a separate Hunyuan3D 2.1 route.

## Handoff / completion

Implementation and reproducible geometry/export verification are complete. Do not represent the example-view smoke as proof of car reconstruction quality, native desktop interaction, or the 20-photo memory ceiling. The diagnostic GLB/STL and JSON remain under `output/verification/multiphoto/` for local inspection; generated output and weights are intentionally outside the root Git checkpoint.
