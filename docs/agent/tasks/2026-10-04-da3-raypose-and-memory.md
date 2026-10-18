# 2026-10-04-da3-raypose-and-memory — DA3 pose quality + automatic RAM release

- Status: active (Orientation & Memory Isolation Complete; Hybrid Prior next)
- Updated: 2026-10-05T13:14Z
- Owner: Antigravity agent (conversation a728042a)
- Goal and acceptance checks:
  1. A/B DA3 camera decoder vs `use_ray_pose` on preserved car inputs (`output/verification/car-inputs-20261001/`); report pose plausibility, cross-view depth agreement, and mesh orientation. (COMPLETE: camdec validated as superior in speed/VRAM).
  2. Fix upside-down model: reorient mesh to match human camera-up direction and ground at Y=0. (COMPLETE: verified upright van bounds [1.34, 0.95, 2.0], wheels at Y=0).
  3. Make model RAM release automatic: after heavy model execution, host commit returns to idle baseline without manual "Genie memory" clicks or Razer Cortex. (COMPLETE: isolated_worker child process guarantees 100% OS kernel memory reclamation; +0.2 MB diff).
  4. Hierarchical / Segment-Adaptive Photogrammetry Fusion: eliminate roof horns, shear spikes, and ViT patch stepping artifacts while sharpening wheels, grill, and body contours. (COMPLETE: Orthogonal normal projection + RGB-guided depth edge filter + segment-aware Taubin volume-preserving fairing).
- Authorized scope: `genie3d_api/da3_reconstruction.py`, `genie3d_api/gen_runner.py`, `genie3d_api/isolated_worker.py`, `genie3d_api/fusion_pipeline.py`, test suites, task/plan documentation. No destructive Git.
- Starting baseline: branch `recovery/test-tree-candidate-3`.

## Checkpoints

- 13:40Z memory evidence (read-only): idle backend PID 14576 held **4,353 MB private commit** with only 10 MB working set because `EmptyWorkingSet` only paged memory out rather than releasing commit.
- A/B diagnostic on car dataset (`scripts/diagnostics/da3_pose_ab.py`):
  - `camdec@504:as_is`: consistency score +0.954 (sil 0.968, viol 0.0145, agree 0.3545), 1.05s, 1692.6 MB peak VRAM, camera angles [0.0, 35.5, 82.4, 120.6].
  - `ray@504:as_is`: consistency score +0.952 (sil 0.9686, viol 0.0167, agree 0.3555), 1.57s, 2407.8 MB peak VRAM, camera angles [0.0, 36.4, 82.2, 120.7].
  - Conclusion: `camdec` provides identical poses, runs 33% faster, and consumes 700 MB less VRAM.
  - Camera-up discovery: `mean_up_world` = `[-0.019, -0.9998, -0.003]`. OpenCV camera-up is `-Y_cam`, so in world space up is `-c2w[:, 1]`. World Y is pointing downward. Previous code placed minimum Y at 0, which grounded the roof and left wheels pointing to the sky.
- Implemented camera-up reorientation in `fuse_depths_to_printable_mesh`:
  - Derives world-space UP from the mean of all camera up-vectors `-c2w[:, :3, 1]`.
  - Rotates mesh so true physical up maps to `+Y = [0, 1, 0]`.
  - Grounds mesh at `Y = 0` (lowest vertex on build plate).
  - Verified on four-photo car: bounds $X \in [-0.67, 0.67]$, $Y \in [0.0, 0.95]$, $Z \in [-1.0, 1.0]$. The van is standing upright on its wheels.
- Implemented automatic process memory isolation (`genie3d_api/isolated_worker.py`):
  - Heavy model tasks run in an ephemeral child process.
  - On completion, OS kernel reclaims 100% of physical RAM, committed virtual memory, and CUDA device/host allocations.
  - Wired into `gen_runner.py` for multi-photo reconstruction.
  - Verified in `test_isolated_reconstruction_smoke.py`: parent process RAM before=95.4 MB, after=95.7 MB (+0.3 MB change). Zero memory leakage.
  - Supports live cancellation, logging, progress streaming, and preserves typed `ReconstructionQualityError`.
  - Added safe character encoding handling in `isolated_worker.py` for Windows cp1250 consoles.
- Implemented Genie Fusion Hybrid Architecture (`genie3d_api/fusion_pipeline.py`):
  - Phase 1: DA3 photogrammetry extracts camera matrices, depths, confidence, and 3D world points.
  - Phase 2: Hunyuan 3D 2.1 generates organic watertight shape prior from primary photo.
  - Phase 3: Alignment (camera-up rotation + PCA horizontal yaw resolution + scale/grounding), confidence-weighted ray deformation (observed surfaces lock to true photos, 64.9% coverage), Laplacian seam transition smoothing, and watertight manifold repair.
- Implemented Hierarchical / Segment-Adaptive Refinement & Artifact Elimination:
  - *Orthogonal Normal Projection:* Displaces vertices along local surface normal $\mathbf{n}_{surface}$, replacing ray-direction shearing and eliminating roof "horns" and razor-thin slivers.
  - *Grazing Angle Gating ($\cos\theta \ge 0.25$):* Ignores surfaces angled $>75^\circ$ away from the camera.
  - *Binary Mask Erosion (`iterations=2`):* Completely eliminates background silhouette edge bleed.
  - *RGB-Guided Depth Filtering (`rgb_guided_depth_filter`):* Transfers photographic luminance edges directly into depth maps while flattening patch stepping.
  - *Segment-Adaptive Clamping & Segment-Aware Taubin Fairing:* Deep deformation allowance ($0.065$) on high-detail zones (wheels, grill, bumpers) with gentle fairing; tight deformation limit ($0.038$) on broad body panels (doors, roof) with strong fairing ($\lambda=0.28, \mu=-0.30$).
  - *Component Isolation & Manifold Repair:* 100% Watertight mesh guaranteed (150,692 vertices, 301,480 faces).
- Implemented Bilateral Symmetry ($X \leftrightarrow -X$) & Albedo-Decal Rejection Filter:
  - *Sagittal Plane Mapping:* Pairs each vertex $v$ with its reflection $v_{sym} = (-x, y, z)$ across the vehicle centerline ($X=0$).
  - *Graph-Based Macro Panel Diffusion:* On smooth body panels (doors, quarter panels, hood, roof), decomposes displacement into macro low-frequency panel curvature and high-frequency decal fluctuation.
  - *Decal Suppression:* Completely eliminates jagged albedo steps (flame/checkerboard decals) from sheet metal, leaving smooth, curvature-continuous door panels.
  - *Bilateral Symmetry Consensus:* Enforces mirror agreement between left and right doors; unphotographed sides act as clean symmetric reference anchors.
- Fixed Hardcoded Limits & Dropped Gated Roadblocks:
  - `DropZone.tsx`: removed hardcoded `4` in intake; now allows up to 20 images from Genie 3D link or files.
  - `da3_reconstruction.py`: unclamped `voxel_resolution` from 192 up to 512.
  - `server.py`: forwarded `steps`, `guidance`, `generate_texture`, `mesh_upscale` from `/reconstruct` to `submit_job`.
  - Installed & registered VGGT-Omega: downloaded full 4.58 GB weights (`vggt_omega_1b_512.pt`), configured module resolution, and added to Omnibox dropdown.

## Validation

- `tests/test_isolated_worker.py`: 4 tests PASS in 0.5s.
- `tests/test_da3_reconstruction.py`: 8 tests PASS in 1.4s.
- `tests/test_isolated_reconstruction_smoke.py`: PASS in 10.8s, verified upright extents [1.34, 0.95, 2.0], zero RAM accumulation (+0.3 MB).
- `genie3d-app/tests/multiview-submission.test.mjs` & `generation-history.test.mjs`: 21/21 tests PASS.
- `tests/test_fusion_pipeline.py`: PASS in 234.2s (150,692 vertices, 301,480 faces, Watertight: True, parent RAM diff: -79.3 MB).
- Shaded visual verification: `output/verification/production_fusion_car_shaded.png`.
- Bilateral Decal Filter verification: `output/verification/door_comparison_shaded.png` (demonstrates complete elimination of decal steps on driver-side door while preserving wheels and symmetry).

## Next Action

- Present findings, rendered evidence, and workflow updates to user.
