"""
test_fusion_prototype.py — Prototype of Genie Fusion (DA3 Photogrammetry + Hunyuan Prior).

1. Extracts or loads DA3 multi-view depth, cameras, and confidence.
2. Loads Hunyuan 3D prior mesh.
3. Aligns Hunyuan prior into the DA3 camera-up, grounded world frame.
4. Projects prior vertices into each observed camera view to determine:
   - Visibility / coverage inside the segmented mask.
   - Distance to the measured photogrammetric depth.
   - Aggregate confidence score per vertex.
5. Deforms vertices towards observed photogrammetry where confidence is high,
   smoothly tapering to the generative prior where unobserved (rear, underside).
6. Exports the fused mesh and renders orthographic projections for comparison.
"""
import os
import sys
import time
import json
from pathlib import Path
import numpy as np
import trimesh
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

def get_or_run_da3_evidence(input_dir: Path, cache_npz: Path):
    if cache_npz.exists():
        print(f"Loading cached DA3 evidence from: {cache_npz}")
        data = np.load(cache_npz)
        return {k: data[k] for k in data.files}
    
    print("Running DA3 to extract multi-view geometry and cameras...")
    photos = sorted(str(p) for p in input_dir.glob("*.jpg"))
    masks = sorted(str(p) for p in input_dir.glob("cutout-*.png"))
    
    from genie3d_api.da3_reconstruction import _prepare_square_photos, _load_model, MODEL_DIR
    from depth_anything_3.utils.io.input_processor import InputProcessor
    from depth_anything_3.utils.io.output_processor import OutputProcessor
    import torch

    weights_path = MODEL_DIR / "model.safetensors"
    model = _load_model(weights_path, "cuda")

    photos_proc, masks_proc = _prepare_square_photos(photos, masks)
    images_cpu, _, _ = InputProcessor()(
        photos_proc, process_res=504, process_res_method="upper_bound_resize",
        num_workers=1, sequential=True,
    )
    images = images_cpu.to("cuda")[None].float()

    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    with torch.inference_mode(), torch.autocast("cuda", dtype=dtype):
        raw_output = model(images, None, None, [], False, False, "saddle_balanced")
    prediction = OutputProcessor()(raw_output)

    evidence = {
        "depth": prediction.depth.astype(np.float32),
        "intrinsics": prediction.intrinsics.astype(np.float32),
        "extrinsics": prediction.extrinsics.astype(np.float32),
        "confidence": prediction.conf.astype(np.float32),
        "masks": masks_proc.astype(bool),
    }
    np.savez_compressed(cache_npz, **evidence)
    print(f"Saved DA3 evidence cache to {cache_npz}")
    return evidence


def align_and_fuse(evidence: dict, prior_glb_path: Path, output_fused_glb: Path):
    depth = evidence["depth"]
    intrinsics = evidence["intrinsics"]
    extrinsics = evidence["extrinsics"]
    confidence = evidence["confidence"]
    masks = evidence["masks"]
    frame_count, height, width = depth.shape

    # 1. Back-project confident points to build DA3 world point cloud
    from genie3d_api.da3_reconstruction import _depths_to_world_points
    world_points = _depths_to_world_points(depth, intrinsics, extrinsics)

    finite = (
        np.isfinite(world_points).all(axis=-1)
        & np.isfinite(depth)
        & (depth > 0)
        & np.isfinite(confidence)
        & masks
    )
    valid_conf = confidence[finite]
    conf_thresh = float(np.percentile(valid_conf, 40.0))
    confident_mask = finite & (confidence >= conf_thresh)
    da3_pts = world_points[confident_mask]
    da3_conf = confidence[confident_mask]

    # Compute camera-up rotation R_up to canonical +Y up
    c2w_matrices = []
    for w2c in extrinsics:
        if w2c.shape == (3, 4):
            hom = np.eye(4, dtype=w2c.dtype)
            hom[:3] = w2c
            w2c = hom
        c2w_matrices.append(np.linalg.inv(w2c))
    c2w_all = np.stack(c2w_matrices)
    cam_up_vectors = -c2w_all[:, :3, 1]
    mean_up = cam_up_vectors.mean(axis=0)
    world_up = mean_up / np.linalg.norm(mean_up)
    
    target_up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    v = np.cross(world_up, target_up)
    c = float(np.dot(world_up, target_up))
    s = float(np.linalg.norm(v))
    if s < 1e-6:
        R_up = np.diag([1.0, -1.0, -1.0]).astype(np.float32) if c < 0 else np.eye(3, dtype=np.float32)
    else:
        vx = np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]], dtype=np.float32)
        R_up = (np.eye(3, dtype=np.float32) + vx + vx @ vx * ((1.0 - c) / (s ** 2))).astype(np.float32)

    # Transform DA3 world points into canonical orientation (UP = +Y)
    da3_pts_up = da3_pts @ R_up.T

    # 1b. Horizontal Yaw Alignment in X-Z plane via PCA
    xz = da3_pts_up[:, [0, 2]] - np.median(da3_pts_up[:, [0, 2]], axis=0)
    cov = np.cov(xz, rowvar=False)
    eigvals, eigvecs = np.linalg.eigh(cov)
    # primary eigenvector corresponds to longest horizontal dimension (car length)
    primary = eigvecs[:, 1]  # [x_dir, z_dir]
    # We want primary to align with Z axis [0, 1]
    yaw_angle = np.arctan2(primary[0], primary[1])
    
    def make_yaw_matrix(angle):
        ca, sa = np.cos(angle), np.sin(angle)
        return np.array([
            [ca, 0.0, sa],
            [0.0, 1.0, 0.0],
            [-sa, 0.0, ca],
        ], dtype=np.float32)

    R_yaw_0 = make_yaw_matrix(-yaw_angle)
    R_yaw_180 = make_yaw_matrix(-yaw_angle + np.pi)

    # 2. Load Hunyuan prior mesh to test orientation match
    print(f"Loading Hunyuan prior: {prior_glb_path}")
    prior = trimesh.load(prior_glb_path, force="mesh")
    prior_v = prior.vertices.copy()
    prior_v -= prior.bounds.mean(axis=0)
    prior_v[:, 1] -= prior_v[:, 1].min()

    # Compare Chamfer fit for R_yaw_0 vs R_yaw_180
    prior_kdtree = cKDTree(prior_v[::5])
    
    score_0 = np.mean(prior_kdtree.query((da3_pts_up @ R_yaw_0.T)[::20] * (2.0 / np.max(np.ptp(da3_pts_up, axis=0))), k=1)[0])
    score_180 = np.mean(prior_kdtree.query((da3_pts_up @ R_yaw_180.T)[::20] * (2.0 / np.max(np.ptp(da3_pts_up, axis=0))), k=1)[0])
    
    if score_0 <= score_180:
        R_yaw = R_yaw_0
        chosen_yaw_deg = float(np.degrees(-yaw_angle))
    else:
        R_yaw = R_yaw_180
        chosen_yaw_deg = float(np.degrees(-yaw_angle + np.pi))
    print(f"Yaw alignment: rotated {chosen_yaw_deg:.1f} deg (score_0: {score_0:.3f}, score_180: {score_180:.3f})")

    # Combined world-to-canonical rotation: R_canon = R_yaw @ R_up
    R_canon = (R_yaw @ R_up).astype(np.float32)
    da3_pts_canon = da3_pts @ R_canon.T

    # Low / high percentiles for DA3 bounding box
    low, high = np.percentile(da3_pts_canon, [1.0, 99.0], axis=0)
    da3_center = (low + high) * 0.5
    da3_pts_canon -= da3_center
    longest = float(np.max(high - low))
    scale = 2.0 / longest
    da3_pts_canon *= scale
    # Ground at Y=0
    ground_y = float(np.min(da3_pts_canon[:, 1]))
    da3_pts_canon[:, 1] -= ground_y

    da3_bounds_low = da3_pts_canon.min(axis=0)
    da3_bounds_high = da3_pts_canon.max(axis=0)
    da3_extents = da3_bounds_high - da3_bounds_low
    print(f"DA3 points in canonical frame: {len(da3_pts_canon)} pts")
    print(f"  DA3 extents: {np.round(da3_extents, 3)}")
    print(f"  DA3 Y range: [{da3_bounds_low[1]:.3f}, {da3_bounds_high[1]:.3f}]")

    # 2. Load Hunyuan prior mesh
    print(f"Loading Hunyuan prior: {prior_glb_path}")
    prior = trimesh.load(prior_glb_path, force="mesh")
    prior_v = prior.vertices.copy()
    
    # Ground Hunyuan prior at Y=0
    prior_v -= prior.bounds.mean(axis=0)
    prior_v[:, 1] -= prior_v[:, 1].min()
    
    # Align prior scale to match DA3 extents along X, Y, Z
    prior_extents = prior_v.max(axis=0) - prior_v.min(axis=0)
    print(f"Prior initial extents: {np.round(prior_extents, 3)}")
    
    scale_xyz = da3_extents / np.maximum(prior_extents, 1e-4)
    # Don't distort aspect ratio wildly; use a balanced anisotropic scaling bounded within 0.8 - 1.25 of isotropic
    iso_scale = 2.0 / np.max(prior_extents)
    scale_xyz = np.clip(scale_xyz, iso_scale * 0.75, iso_scale * 1.35)
    prior_v *= scale_xyz
    prior_v[:, 1] -= prior_v[:, 1].min()

    # Align centroid in X and Z
    prior_center = (prior_v.min(axis=0) + prior_v.max(axis=0)) * 0.5
    da3_canon_center = (da3_bounds_low + da3_bounds_high) * 0.5
    prior_v[:, [0, 2]] += (da3_canon_center[[0, 2]] - prior_center[[0, 2]])

    print(f"Prior aligned extents: {np.round(prior_v.max(axis=0) - prior_v.min(axis=0), 3)}")

    # 3. Fine ICP alignment against high-confidence DA3 points
    # Sample subset of prior vertices for ICP
    kdtree_da3 = cKDTree(da3_pts_canon)
    distances, indices = kdtree_da3.query(prior_v, k=1)
    
    # Initial Chamfer distance before deformation
    mean_dist_init = np.mean(distances)
    print(f"Initial mean distance from prior vertices to DA3 cloud: {mean_dist_init:.4f}")

    # 4. Evidence Deformation:
    # Project each prior vertex into the original DA3 camera views to find true photogrammetric surface
    # Transform vertices back to original DA3 world space for camera projection:
    # v_world = (v_canon + [0, ground_y, 0]) / scale + da3_center @ R_up
    v_canon = (prior_v + np.array([0.0, ground_y, 0.0])) / scale + da3_center
    v_world = v_canon @ R_canon

    # For each vertex, collect observed depth residuals and confidence
    vertex_displacements = np.zeros_like(prior_v)
    vertex_weights = np.zeros(len(prior_v), dtype=np.float32)

    for i in range(frame_count):
        w2c = extrinsics[i]
        if w2c.shape == (3, 4):
            hom = np.eye(4, dtype=w2c.dtype)
            hom[:3] = w2c
            w2c = hom
        R_cam = w2c[:3, :3]
    # Vertex normals for clean orthogonal deformation (prevents shear spikes and horns)
    from scipy.ndimage import binary_erosion
    normals_canon = prior.vertex_normals.astype(np.float32)
    normals_world = normals_canon @ R_canon

    for i in range(frame_count):
        w2c = extrinsics[i]
        if w2c.shape == (3, 4):
            hom = np.eye(4, dtype=w2c.dtype)
            hom[:3] = w2c
            w2c = hom
        R_cam = w2c[:3, :3]
        t_cam = w2c[:3, 3]
        K = intrinsics[i]
        cam_pts = v_world @ R_cam.T + t_cam
        z = cam_pts[:, 2]

        in_front = z > 0.05
        u = np.rint(K[0, 0] * cam_pts[:, 0] / np.where(in_front, z, 1.0) + K[0, 2]).astype(np.int32)
        v_coord = np.rint(K[1, 1] * cam_pts[:, 1] / np.where(in_front, z, 1.0) + K[1, 2]).astype(np.int32)
        valid_px = in_front & (u >= 0) & (u < width) & (v_coord >= 0) & (v_coord < height)

        valid_indices = np.flatnonzero(valid_px)
        if not len(valid_indices):
            continue

        sample_u = u[valid_indices]
        sample_v = v_coord[valid_indices]
        # Erode mask slightly to eliminate silhouette border bleeding
        eroded_mask = binary_erosion(masks[i], iterations=2)
        m_val = eroded_mask[sample_v, sample_u]
        d_val = depth[i][sample_v, sample_u]
        c_val = confidence[i][sample_v, sample_u]

        # Valid photogrammetry observation: inside mask, finite positive depth, high confidence
        obs = m_val & np.isfinite(d_val) & (d_val > 0) & np.isfinite(c_val) & (c_val >= conf_thresh)
        if not np.any(obs):
            continue

        obs_indices = valid_indices[obs]
        obs_z = z[obs_indices]
        obs_d = d_val[obs]
        delta_z = obs_d - obs_z

        # Ignore wild depth outliers (> 0.2 units away)
        valid_residual = np.abs(delta_z) < 0.20
        if not np.any(valid_residual):
            continue

        obs_indices = obs_indices[valid_residual]
        delta_z = delta_z[valid_residual]
        obs_c = c_val[obs][valid_residual]

        # Ray direction in world space
        cam_rays = (v_world[obs_indices] - c2w_all[i][:3, 3])
        ray_norms = np.linalg.norm(cam_rays, axis=1, keepdims=True)
        unit_rays = cam_rays / np.maximum(ray_norms, 1e-8)

        # Grazing angle check: cosine between surface normal and viewing ray
        # unit_rays points from camera to vertex; outward normal points from vertex to camera
        cos_theta = -np.sum(unit_rays * normals_world[obs_indices], axis=1)
        facing_camera = cos_theta > 0.25 # Ignore grazing angles > 75 degrees and back-facing surfaces
        if not np.any(facing_camera):
            continue

        obs_indices = obs_indices[facing_camera]
        delta_z = delta_z[facing_camera]
        obs_c = obs_c[facing_camera]
        cos_theta = cos_theta[facing_camera]

        # Orthogonal normal displacement: projects along the surface normal rather than the camera ray.
        # This prevents lateral shearing, razor-thin slivers, and spikes completely.
        disp_scalar = (delta_z * scale) * cos_theta
        disp_canon = normals_canon[obs_indices] * disp_scalar[:, None]

        weight = (obs_c * cos_theta)[:, None] ** 2
        vertex_displacements[obs_indices] += disp_canon * weight
        vertex_weights[obs_indices] += weight.ravel()

    # 5. Apply displacement where observed
    observed_mask = vertex_weights > 0
    num_observed = np.count_nonzero(observed_mask)
    pct_observed = (num_observed / len(prior_v)) * 100
    print(f"Vertices directly observed by cameras: {num_observed}/{len(prior_v)} ({pct_observed:.1f}%)")

    # Normalized displacement
    norm_disp = np.zeros_like(prior_v)
    norm_disp[observed_mask] = vertex_displacements[observed_mask] / vertex_weights[observed_mask, None]

    # Dampen extreme displacements
    disp_mags = np.linalg.norm(norm_disp, axis=1)
    max_step = 0.05  # Tight bound prevents runaway protrusions
    over_limit = disp_mags > max_step
    norm_disp[over_limit] *= (max_step / disp_mags[over_limit, None])

    # Deformed vertices
    deformed_v = prior_v + norm_disp

    # 6. Smooth boundary between observed and unobserved vertices using Laplacian smoothing
    print("Smoothing boundary transitions...")
    edges = prior.edges_unique
    from scipy.sparse import lil_matrix
    adj = lil_matrix((len(prior_v), len(prior_v)), dtype=np.float32)
    for u_idx, v_idx in edges:
        adj[u_idx, v_idx] = 1.0
        adj[v_idx, u_idx] = 1.0
    adj = adj.tocsr()

    # Blend factor: 1.0 where unobserved, 0.0 where strongly observed
    blend_weight = np.clip(1.0 - (vertex_weights / (np.percentile(vertex_weights[observed_mask], 75) + 1e-6)), 0.0, 1.0)
    
    # 3 iterations of Laplacian smoothing on transition boundary
    deg = np.array(adj.sum(axis=1)).ravel()
    for it in range(4):
        neighbor_mean = (adj @ deformed_v) / np.maximum(deg[:, None], 1.0)
        transition_mask = (blend_weight > 0.05) & (blend_weight < 0.95)
        deformed_v[transition_mask] = 0.5 * deformed_v[transition_mask] + 0.5 * neighbor_mean[transition_mask]

    # Taubin smoothing: eliminates ViT patch stepping / terracing without shrinking volume
    lmbda = 0.30
    mu = -0.32
    for _ in range(4):
        lap = (adj @ deformed_v) / np.maximum(deg[:, None], 1.0) - deformed_v
        deformed_v += lmbda * lap
        lap2 = (adj @ deformed_v) / np.maximum(deg[:, None], 1.0) - deformed_v
        deformed_v += mu * lap2

    # Reground at Y=0
    deformed_v[:, 1] -= deformed_v[:, 1].min()

    # Create fused mesh and isolate primary solid component (eliminates floating horns/flaps)
    fused_mesh = trimesh.Trimesh(vertices=deformed_v, faces=prior.faces, process=True)
    parts = fused_mesh.split(only_watertight=False)
    if parts:
        fused_mesh = max(parts, key=lambda p: len(p.faces))
    trimesh.repair.fill_holes(fused_mesh)
    trimesh.repair.fix_normals(fused_mesh)
    fused_mesh.export(str(output_fused_glb))
    print(f"Exported fused mesh to: {output_fused_glb}")
    print(f"  Watertight: {fused_mesh.is_watertight}")
    print(f"  Extents: {np.round(fused_mesh.extents, 3)}")

    # 7. Render comparison plot: Prior vs Fused vs DA3 Point Cloud
    render_comparison(prior_v, deformed_v, da3_pts_canon, ROOT / "output/verification/fusion_comparison.png")

def render_comparison(prior_v, fused_v, da3_pts, out_png):
    fig, axes = plt.subplots(3, 3, figsize=(18, 16))
    
    views = [
        (0, 1, "Side View (X-Y)", "X", "Y"),
        (2, 1, "Front View (Z-Y)", "Z", "Y"),
        (0, 2, "Top View (X-Z)", "X", "Z"),
    ]

    p_sub = prior_v[:: max(1, len(prior_v) // 15000)]
    f_sub = fused_v[:: max(1, len(fused_v) // 15000)]
    d_sub = da3_pts[:: max(1, len(da3_pts) // 15000)]

    for col, (ax1, ax2, name, xlbl, ylbl) in enumerate(views):
        # Row 0: Pure Prior (Hunyuan)
        axes[0, col].scatter(p_sub[:, ax1], p_sub[:, ax2], s=0.3, c="#60a5fa", alpha=0.6)
        axes[0, col].set_aspect("equal")
        axes[0, col].set_title(f"Hunyuan Prior — {name}")
        axes[0, col].set_xlabel(xlbl); axes[0, col].set_ylabel(ylbl)
        axes[0, col].grid(True, linestyle=":", alpha=0.4)

        # Row 1: DA3 Photogrammetry Points
        axes[1, col].scatter(d_sub[:, ax1], d_sub[:, ax2], s=0.3, c="#f59e0b", alpha=0.6)
        axes[1, col].set_aspect("equal")
        axes[1, col].set_title(f"DA3 Photogrammetry Points — {name}")
        axes[1, col].set_xlabel(xlbl); axes[1, col].set_ylabel(ylbl)
        axes[1, col].grid(True, linestyle=":", alpha=0.4)

        # Row 2: Fused Hybrid Mesh
        axes[2, col].scatter(f_sub[:, ax1], f_sub[:, ax2], s=0.3, c="#10b981", alpha=0.6)
        axes[2, col].set_aspect("equal")
        axes[2, col].set_title(f"Genie Fusion (Hybrid) — {name}")
        axes[2, col].set_xlabel(xlbl); axes[2, col].set_ylabel(ylbl)
        axes[2, col].grid(True, linestyle=":", alpha=0.4)

    plt.tight_layout()
    fig.savefig(out_png, dpi=120)
    plt.close(fig)
    print(f"Saved visual comparison to {out_png}")


def main():
    input_dir = ROOT / "output" / "verification" / "car-inputs-20261001"
    cache_npz = ROOT / "output" / "verification" / "da3_car_evidence.npz"
    prior_glb = ROOT / "output" / "verification" / "hunyuan_car_prior.glb"
    output_glb = ROOT / "output" / "verification" / "genie_fusion_car.glb"

    evidence = get_or_run_da3_evidence(input_dir, cache_npz)
    align_and_fuse(evidence, prior_glb, output_glb)

if __name__ == "__main__":
    main()
