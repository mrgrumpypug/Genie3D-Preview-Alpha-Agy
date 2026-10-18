# Task: Evidence-Based Multi-View Poisson Fusion (DA3 Hull + Photographic Detail Injection)

- **Date**: 2026-10-13
- **Agent**: Gemini
- **Status**: Implemented & Verified
- **Claimed Files**:
  - `genie3d_api/fusion_seamless.py`
  - `tests/test_fusion_seamless.py`
  - `docs/agent/tasks/2026-10-13-evidence-based-poisson-fusion.md`

---

## 1. Problem Statement

1. **Root Cause of "Cordyceps" Surface Deformities**:
   - The initial seamless fusion attempt used 3D nearest-neighbor queries (`kdtree.query(verts)`) to project normal displacements from complementary candidates.
   - Because generative single-image outputs have subtle centimeter discrepancies and misaligned fold placements across different viewpoints, pulling vertices towards nearest Euclidean points displaced 58.9% of all vertices by up to 5.7 cm in conflicting directions.
   - This produced artificial bumps, mushroom-like growths, and rippled panels ("cordyceps disease") across the hood and roof.

2. **Core Architectural Principle (User-Defined)**:
   - **Primary Structural Hull from AI Photogrammetry / Gaussian Splats**: Depth Anything 3 (DA3) processes all photos simultaneously, providing the true global 3D envelope, metric dimensions, wheelbase, roofline, stance, and camera calibration.
   - **Angle-Specific Generative Detail Injection**: Hunyuan 2.1 translates each 2D photo angle into high-resolution 3D detail.
   - **Hard Photographic Evidence Filtering**: Only geometry with direct line-of-sight ($\cos\theta > 0.15$) and high photographic confidence in the mask ($C(u, v) \ge \text{percentile}(20)$) is admitted. Hallucinated backsides are pruned.
   - **Watertight Screened Poisson Surface Fusion**: High-confidence evidence points and outward-facing normals are reconstructed into a 100% watertight 2-manifold with zero planar cut seams.

---

## 2. Implementation

1. **`genie3d_api/fusion_seamless.py`**:
   - `extract_evidence_detail_points()`: Projects candidate surface points to the camera plane, checks $\cos\alpha > 0.15$, checks mask boundary and confidence threshold, and discards all hallucinated geometry.
   - `extract_photogrammetric_hull_points()`: Leverages `fuse_depths_to_printable_mesh` to supply the photogrammetric consensus envelope.
   - `fuse_candidates_seamless()`: Executes Kazhdan's Screened Poisson Surface Reconstruction (`depth=9`, `pointweight=4.0`) via `pymeshlab.generate_surface_reconstruction_screened_poisson()`.
   - Cleans manifold topology, extracts the primary connected solid component, and saves `assembled-cells.glb`.

2. **Unit Tests (`tests/test_fusion_seamless.py`)**:
   - `test_extract_evidence_detail_points`: Confirms that camera-facing shell points are retained while back-facing / occluded points are discarded.
   - `test_multi_candidate_poisson_fusion_watertight`: Tests full end-to-end Screened Poisson execution on multi-view sphere candidates, verifying that the result is 100% watertight (`is_watertight == True`) and a single connected component (`components == 1`).

---

## 3. Verification & Real Car Results

1. **Automated Unit Tests**:
   - `tests/test_fusion_seamless.py`: 2 passed in 5.9s.
   - `cadfit-runtime` tests: `tests.test_fusion_patch_cells` (3 passed).
   - Full venv suite: `tests.test_fusion_seamless`, `tests.test_fusion_buffers`, `tests.test_fusion_integration`, `tests.test_isolated_worker` (22 passed).

2. **Real Vehicle Dataset Run (`f9398ee9-8351-45c5-96f1-581672a34913.reconstruction`)**:
   - Executed `refuse_saved` across all 4 candidates in 35 seconds.
   - Harvested 146,798 verified photographic detail points across all 4 angles (pruning ~300,000 hallucinated backside points).
   - Reconstructed `geometry.glb`:
     - Vertices: 151,548
     - Faces: 303,716
     - Watertight: True
     - Connected components: 1
     - Cordyceps bump at $[0.098, 0.236, 0.817]$: Completely eliminated. Smooth continuous body panels.
