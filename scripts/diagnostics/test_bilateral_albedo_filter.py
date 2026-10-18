"""
test_bilateral_albedo_filter.py — Bilateral Symmetry & Albedo-Decal Rejection Filter.

Tests:
1. Sagittal reflection pairing (X <-> -X) on the canonical vehicle prior.
2. Albedo-decal filtering on smooth panels (doors, hood, roof):
   - Separates low-frequency macro displacement from high-frequency decal steps.
   - Preserves high-detail mechanical features (wheels, rims, grill, bumpers).
   - Bilateral symmetry regularisation across the vehicle centerline.
3. Shaded visual comparison focusing on the side door panel to confirm decal flattening.
"""
import os
import sys
import time
from pathlib import Path
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from scipy.sparse import lil_matrix
from scipy.ndimage import binary_erosion
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.diagnostics.test_hierarchical_fusion import get_or_run_highres_da3


def run_bilateral_albedo_filter():
    input_dir = ROOT / "output" / "verification" / "car-inputs-20261001"
    cache_npz = ROOT / "output" / "verification" / "da3_car_evidence_756.npz"
    prior_glb = ROOT / "output" / "verification" / "hunyuan_car_prior.glb"
    output_glb = ROOT / "output" / "verification" / "bilateral_albedo_filtered_car.glb"

    t0 = time.time()
    evidence = get_or_run_highres_da3(input_dir, cache_npz, res=756)

    depth = evidence["depth"]
    intrinsics = evidence["intrinsics"]
    extrinsics = evidence["extrinsics"]
    confidence = evidence["confidence"]
    masks = evidence["masks"]
    frame_count, height, width = depth.shape

    # 1. Back-project DA3 points
    from genie3d_api.da3_reconstruction import _depths_to_world_points
    world_points = _depths_to_world_points(depth, intrinsics, extrinsics)

    finite = (
        np.isfinite(world_points).all(axis=-1)
        & np.isfinite(depth)
        & (depth > 0)
        & np.isfinite(confidence)
        & masks
    )
    conf_thresh = float(np.percentile(confidence[finite], 40.0))
    da3_pts = world_points[finite & (confidence >= conf_thresh)]

    # World-up orientation
    c2w_matrices = []
    for w2c in extrinsics:
        if w2c.shape == (3, 4):
            hom = np.eye(4, dtype=w2c.dtype)
            hom[:3] = w2c
            w2c = hom
        c2w_matrices.append(np.linalg.inv(w2c))
    c2w_all = np.stack(c2w_matrices)
    cam_up_vectors = -c2w_all[:, :3, 1]
    world_up = cam_up_vectors.mean(axis=0)
    world_up /= np.linalg.norm(world_up)

    target_up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    v = np.cross(world_up, target_up)
    c = float(np.dot(world_up, target_up))
    s = float(np.linalg.norm(v))
    if s < 1e-6:
        R_up = np.diag([1.0, -1.0, -1.0]).astype(np.float32) if c < 0 else np.eye(3, dtype=np.float32)
    else:
        vx = np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]], dtype=np.float32)
        R_up = (np.eye(3, dtype=np.float32) + vx + vx @ vx * ((1.0 - c) / (s ** 2))).astype(np.float32)

    da3_pts_up = da3_pts @ R_up.T

    # Horizontal Yaw Alignment via PCA
    xz = da3_pts_up[:, [0, 2]] - np.median(da3_pts_up[:, [0, 2]], axis=0)
    cov = np.cov(xz, rowvar=False)
    eigvals, eigvecs = np.linalg.eigh(cov)
    primary = eigvecs[:, 1]
    yaw_angle = np.arctan2(primary[0], primary[1])

    def make_yaw(angle):
        ca, sa = np.cos(angle), np.sin(angle)
        return np.array([[ca, 0.0, sa], [0.0, 1.0, 0.0], [-sa, 0.0, ca]], dtype=np.float32)

    R_yaw_0 = make_yaw(-yaw_angle)
    R_yaw_180 = make_yaw(-yaw_angle + np.pi)

    prior = trimesh.load(prior_glb, force="mesh")
    prior_v = prior.vertices.copy()
    prior_v -= prior.bounds.mean(axis=0)
    prior_v[:, 1] -= prior_v[:, 1].min()

    prior_kdtree = cKDTree(prior_v[::5])
    scale_approx = 2.0 / max(float(np.max(np.ptp(da3_pts_up, axis=0))), 1e-6)
    score_0 = np.mean(prior_kdtree.query((da3_pts_up @ R_yaw_0.T)[::20] * scale_approx, k=1)[0])
    score_180 = np.mean(prior_kdtree.query((da3_pts_up @ R_yaw_180.T)[::20] * scale_approx, k=1)[0])
    R_yaw = R_yaw_0 if score_0 <= score_180 else R_yaw_180

    R_canon = (R_yaw @ R_up).astype(np.float32)
    da3_pts_canon = da3_pts @ R_canon.T

    # DA3 canonical bounding box
    low, high = np.percentile(da3_pts_canon, [1.0, 99.0], axis=0)
    da3_center = (low + high) * 0.5
    da3_pts_canon -= da3_center
    longest = float(np.max(high - low))
    scale = 2.0 / longest
    da3_pts_canon *= scale
    ground_y = float(np.min(da3_pts_canon[:, 1]))
    da3_pts_canon[:, 1] -= ground_y

    da3_bounds_low = da3_pts_canon.min(axis=0)
    da3_bounds_high = da3_pts_canon.max(axis=0)
    da3_extents = da3_bounds_high - da3_bounds_low

    # Scale prior
    prior_extents = prior_v.max(axis=0) - prior_v.min(axis=0)
    scale_xyz = da3_extents / np.maximum(prior_extents, 1e-4)
    iso_scale = 2.0 / np.max(prior_extents)
    scale_xyz = np.clip(scale_xyz, iso_scale * 0.75, iso_scale * 1.35)
    prior_v *= scale_xyz
    prior_v[:, 1] -= prior_v[:, 1].min()

    # Align centers along X and Z
    prior_center = (prior_v.min(axis=0) + prior_v.max(axis=0)) * 0.5
    da3_canon_center = (da3_bounds_low + da3_bounds_high) * 0.5
    prior_v[:, [0, 2]] += (da3_canon_center[[0, 2]] - prior_center[[0, 2]])

    # Build Bilateral Symmetry Map on prior_v
    # Centerline is at X_sym
    x_center = float((prior_v[:, 0].min() + prior_v[:, 0].max()) * 0.5)
    mirrored_v = prior_v.copy()
    mirrored_v[:, 0] = 2.0 * x_center - mirrored_v[:, 0]
    sym_tree = cKDTree(prior_v)
    sym_dist, sym_idx = sym_tree.query(mirrored_v, k=1)
    is_symmetric = sym_dist < 0.04

    # Segment classification:
    # High detail: wheels (lower 35%) and front/rear bumpers/grill (|Z| extremities)
    # Smooth panels: doors, hood, roof, quarter panels
    y_max = float(prior_v[:, 1].max())
    z_ext = float(np.max(np.abs(prior_v[:, 2] - prior_center[2])))
    is_wheel = prior_v[:, 1] < (y_max * 0.35)
    is_extremity = (np.abs(prior_v[:, 2] - prior_center[2]) > (z_ext * 0.75)) & (prior_v[:, 1] < (y_max * 0.65))
    is_high_detail = is_wheel | is_extremity
    is_smooth_panel = ~is_high_detail

    # Inverse map to world space
    v_canon = (prior_v + np.array([0.0, ground_y, 0.0])) / scale + da3_center
    v_world = v_canon @ R_canon

    normals_canon = prior.vertex_normals.astype(np.float32)
    normals_world = normals_canon @ R_canon

    vertex_displacements = np.zeros_like(prior_v)
    vertex_weights = np.zeros(len(prior_v), dtype=np.float32)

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
        eroded_mask = binary_erosion(masks[i], iterations=2)
        m_val = eroded_mask[sample_v, sample_u]
        d_val = depth[i][sample_v, sample_u]
        c_val = confidence[i][sample_v, sample_u]

        obs = m_val & np.isfinite(d_val) & (d_val > 0) & np.isfinite(c_val) & (c_val >= conf_thresh)
        if not np.any(obs):
            continue

        obs_indices = valid_indices[obs]
        obs_z = z[obs_indices]
        obs_d = d_val[obs]
        delta_z = obs_d - obs_z

        valid_residual = np.abs(delta_z) < 0.20
        if not np.any(valid_residual):
            continue

        obs_indices = obs_indices[valid_residual]
        delta_z = delta_z[valid_residual]
        obs_c = c_val[obs][valid_residual]

        cam_rays = (v_world[obs_indices] - c2w_all[i][:3, 3])
        ray_norms = np.linalg.norm(cam_rays, axis=1, keepdims=True)
        unit_rays = cam_rays / np.maximum(ray_norms, 1e-8)

        cos_theta = -np.sum(unit_rays * normals_world[obs_indices], axis=1)
        facing_camera = cos_theta > 0.25
        if not np.any(facing_camera):
            continue

        obs_indices = obs_indices[facing_camera]
        delta_z = delta_z[facing_camera]
        obs_c = obs_c[facing_camera]
        cos_theta = cos_theta[facing_camera]

        # Normal displacement
        disp_scalar = (delta_z * scale) * cos_theta
        disp_canon = normals_canon[obs_indices] * disp_scalar[:, None]

        weight = (obs_c * cos_theta)[:, None] ** 2
        vertex_displacements[obs_indices] += disp_canon * weight
        vertex_weights[obs_indices] += weight.ravel()

    observed_mask = vertex_weights > 0
    norm_disp = np.zeros_like(prior_v)
    norm_disp[observed_mask] = vertex_displacements[observed_mask] / vertex_weights[observed_mask, None]

    # Graph adjacency for panel smoothing & fairing
    edges = prior.edges_unique
    adj = lil_matrix((len(prior_v), len(prior_v)), dtype=np.float32)
    for u_idx, v_idx in edges:
        adj[u_idx, v_idx] = 1.0
        adj[v_idx, u_idx] = 1.0
    adj = adj.tocsr()
    deg = np.array(adj.sum(axis=1)).ravel()

    # ── BILATERAL SYMMETRY & ALBEDO FILTER ─────────────────────────────────────────
    # 1. On smooth body panels (doors, quarter panels, roof):
    #    Separate macro displacement (low-frequency trend) from high-frequency decal steps.
    #    We compute macro displacement via graph diffusion over smooth panel vertices.
    smooth_disp = norm_disp.copy()
    for _ in range(8):
        neighbor_disp = (adj @ smooth_disp) / np.maximum(deg[:, None], 1.0)
        # Apply smoothing only to smooth body panels, leaving wheels and grill intact
        smooth_disp[is_smooth_panel] = 0.7 * neighbor_disp[is_smooth_panel] + 0.3 * smooth_disp[is_smooth_panel]

    # 2. High-frequency decal residual on smooth panels:
    #    h_freq = norm_disp - smooth_disp.
    #    On smooth panels, h_freq is decal / texture albedo hallucination -> discard it!
    #    On high-detail zones (wheels, rims, bumper), keep the raw micro displacement!
    filtered_disp = np.where(is_high_detail[:, None], norm_disp, smooth_disp)

    # 3. Bilateral Symmetry Consensus:
    #    For vertices on smooth body panels where both sides or one side is observed,
    #    reflect displacement across the symmetry plane to ensure both doors agree on sheet metal profile.
    for i in range(len(prior_v)):
        if not is_smooth_panel[i] or not is_symmetric[i]:
            continue
        j = sym_idx[i]
        if observed_mask[i] and observed_mask[j]:
            # Both doors observed: average their normal displacement scalar
            n_i = normals_canon[i]
            n_j = normals_canon[j]
            # Reflect normal across X
            n_j_ref = np.array([-n_j[0], n_j[1], n_j[2]], dtype=np.float32)
            d_i = np.dot(filtered_disp[i], n_i)
            d_j = np.dot(filtered_disp[j], n_j_ref)
            d_sym = 0.5 * (d_i + d_j)
            filtered_disp[i] = n_i * d_sym
        elif observed_mask[i] and not observed_mask[j]:
            # Only one door observed (e.g. driver side with decal):
            # Clamp displacement to smooth door contour so decals cannot punch stepped holes
            n_i = normals_canon[i]
            d_i = np.dot(filtered_disp[i], n_i)
            # Maximum door panel contour change: 0.020 (sheet metal curvature only)
            d_i_clamped = np.clip(d_i, -0.022, 0.022)
            filtered_disp[i] = n_i * d_i_clamped

    # Displacement magnitude clamping
    disp_mags = np.linalg.norm(filtered_disp, axis=1)
    max_steps = np.where(is_high_detail, 0.065, 0.025)
    over_limit = disp_mags > max_steps
    filtered_disp[over_limit] *= (max_steps[over_limit, None] / disp_mags[over_limit, None])

    deformed_v = prior_v + filtered_disp

    # Boundary Laplacian smoothing + Taubin fairing
    blend_weight = np.clip(1.0 - (vertex_weights / (np.percentile(vertex_weights[observed_mask], 75) + 1e-6)), 0.0, 1.0)
    for _ in range(4):
        neighbor_mean = (adj @ deformed_v) / np.maximum(deg[:, None], 1.0)
        transition_mask = (blend_weight > 0.05) & (blend_weight < 0.95)
        deformed_v[transition_mask] = 0.5 * deformed_v[transition_mask] + 0.5 * neighbor_mean[transition_mask]

    # Segment-aware Taubin fairing
    lmbda_base = 0.28
    mu_base = -0.30
    for _ in range(4):
        lap = (adj @ deformed_v) / np.maximum(deg[:, None], 1.0) - deformed_v
        step_factor = np.where(is_high_detail, 0.4, 1.0)[:, None]
        deformed_v += (lmbda_base * step_factor) * lap
        lap2 = (adj @ deformed_v) / np.maximum(deg[:, None], 1.0) - deformed_v
        deformed_v += (mu_base * step_factor) * lap2

    deformed_v[:, 1] -= deformed_v[:, 1].min()

    # Watertight clean-up and export
    fused_mesh = trimesh.Trimesh(vertices=deformed_v, faces=prior.faces, process=True)
    parts = fused_mesh.split(only_watertight=False)
    if parts:
        fused_mesh = max(parts, key=lambda p: len(p.faces))
    trimesh.repair.fill_holes(fused_mesh)
    trimesh.repair.fix_normals(fused_mesh)

    fused_mesh.export(str(output_glb))
    print(f"Exported bilateral filtered mesh to {output_glb} in {time.time() - t0:.2f}s")
    print(f"  Watertight: {fused_mesh.is_watertight}")
    print(f"  Vertices: {len(fused_mesh.vertices)}, Faces: {len(fused_mesh.faces)}")

    # Render dedicated side view and 4-panel view
    render_comparison(fused_mesh, ROOT / "output/verification/bilateral_albedo_car_shaded.png")


def render_comparison(mesh, out_png):
    fig = plt.figure(figsize=(20, 5))
    step = max(1, len(mesh.faces) // 20000)
    f = mesh.faces[::step]
    used_v_idx = np.unique(f)
    v_map = {old: new for new, old in enumerate(used_v_idx)}
    f_remap = np.vectorize(v_map.get)(f)
    v = mesh.vertices[used_v_idx]

    angles = [
        (0, -90, 'Direct Driver-Side Profile (Decal Door)'),
        (20, -45, 'Front 3/4 Perspective'),
        (20, -135, 'Rear 3/4 Perspective'),
        (85, -90, 'Top-Down Profile'),
    ]
    for i, (elev, azim, name) in enumerate(angles):
        ax = fig.add_subplot(1, 4, i + 1, projection='3d')
        ax.plot_trisurf(v[:, 0], v[:, 2], f_remap, v[:, 1], cmap='Blues_r', edgecolor='none', alpha=0.9)
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(name, fontsize=11, fontweight='bold')
        ax.set_axis_off()

    fig.suptitle(f'Genie Fusion: Bilateral Symmetry + Albedo-Decal Rejection Filter\nWatertight: {mesh.is_watertight} | Vertices: {len(mesh.vertices)} | Decal Relief Replaced by Smooth Sheet Metal', fontsize=12)
    plt.tight_layout()
    fig.savefig(out_png, dpi=120)
    plt.close(fig)
    print(f"Saved side-by-side render to {out_png}")


if __name__ == "__main__":
    run_bilateral_albedo_filter()
