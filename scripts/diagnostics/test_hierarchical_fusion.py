"""
test_hierarchical_fusion.py — Hierarchical / Multi-Scale Segmented Photogrammetry Fusion.

1. High-resolution DA3 extraction (756 px, 2.25x more ViT depth tokens).
2. RGB-guided depth refinement: transfers crisp photo edge details (grill, wheel rims,
   door seams, window frames) directly into the depth maps while flattening patch stepping.
3. Segment-adaptive deformation:
   - High-detail zones (wheels, grill, bumpers) allow deeper physical deformation.
   - Broad body panels (doors, quarter panels, roof) enforce smooth curvature fairing.
4. Normal-projected deformation + grazing-angle gating (no roof horns or shear spikes).
5. Watertight cleanup and shaded rendering.
"""
import os
import sys
import time
from pathlib import Path
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from scipy.sparse import lil_matrix
from scipy.ndimage import binary_erosion, uniform_filter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def rgb_guided_depth_filter(depth_map: np.ndarray, rgb_img: np.ndarray, radius: int = 5, eps: float = 1e-3) -> np.ndarray:
    """
    Fast Guided Filter using RGB luminance to guide depth:
    Sharpens geometric edges where physical contrast exists in the photo (grill, rims, trim),
    while smoothing away ViT patch stepping on smooth panels (doors, hood).
    """
    # RGB to grayscale guidance
    if rgb_img.ndim == 3:
        I = (0.299 * rgb_img[:, :, 0] + 0.587 * rgb_img[:, :, 1] + 0.114 * rgb_img[:, :, 2]) / 255.0
    else:
        I = rgb_img / 255.0
    P = depth_map.astype(np.float64)

    # Box filters using uniform_filter
    size = 2 * radius + 1
    mean_I = uniform_filter(I, size=size)
    mean_P = uniform_filter(P, size=size)
    mean_IP = uniform_filter(I * P, size=size)
    cov_IP = mean_IP - mean_I * mean_P

    mean_II = uniform_filter(I * I, size=size)
    var_I = mean_II - mean_I * mean_I

    # Linear coefficients a and b
    a = cov_IP / (var_I + eps)
    b = mean_P - a * mean_I

    mean_a = uniform_filter(a, size=size)
    mean_b = uniform_filter(b, size=size)

    q = mean_a * I + mean_b
    return q.astype(np.float32)


def get_or_run_highres_da3(input_dir: Path, cache_npz: Path, res: int = 756):
    if cache_npz.exists():
        print(f"Loading cached high-res DA3 evidence from: {cache_npz}")
        data = np.load(cache_npz)
        return {k: data[k] for k in data.files}

    print(f"Running DA3 at {res}px (high-resolution token density)...")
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
        photos_proc, process_res=res, process_res_method="upper_bound_resize",
        num_workers=1, sequential=True,
    )
    images = images_cpu.to("cuda")[None].float()

    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    with torch.inference_mode(), torch.autocast("cuda", dtype=dtype):
        raw_output = model(images, None, None, [], False, False, "saddle_balanced")
    prediction = OutputProcessor()(raw_output)

    # Apply RGB-guided filtering to each view's depth using photos_proc
    refined_depths = []
    for idx in range(len(photos_proc)):
        raw_d = prediction.depth[idx]
        img = photos_proc[idx]
        from PIL import Image
        if hasattr(img, "convert"):
            img_rgb = img.convert("RGB")
            if img_rgb.size != (raw_d.shape[1], raw_d.shape[0]):
                img_rgb = img_rgb.resize((raw_d.shape[1], raw_d.shape[0]), Image.Resampling.BILINEAR)
            rgb_arr = np.array(img_rgb)
        else:
            rgb_arr = np.array(img)
        filtered_d = rgb_guided_depth_filter(raw_d, rgb_arr, radius=4, eps=2e-3)
        refined_depths.append(filtered_d)

    target_h, target_w = prediction.depth.shape[1], prediction.depth.shape[2]
    resized_masks = []
    for m in masks_proc:
        m_img = Image.fromarray(m.astype(np.uint8) * 255).resize((target_w, target_h), Image.Resampling.NEAREST)
        resized_masks.append(np.array(m_img) > 128)
    masks_proc = np.stack(resized_masks)

    evidence = {
        "depth": np.stack(refined_depths).astype(np.float32),
        "intrinsics": prediction.intrinsics.astype(np.float32),
        "extrinsics": prediction.extrinsics.astype(np.float32),
        "confidence": prediction.conf.astype(np.float32),
        "masks": masks_proc.astype(bool),
    }
    np.savez_compressed(cache_npz, **evidence)
    print(f"Saved high-res DA3 evidence to: {cache_npz}")
    return evidence


def run_hierarchical_fusion():
    input_dir = ROOT / "output" / "verification" / "car-inputs-20261001"
    cache_npz = ROOT / "output" / "verification" / "da3_car_evidence_756.npz"
    prior_glb = ROOT / "output" / "verification" / "hunyuan_car_prior.glb"
    output_glb = ROOT / "output" / "verification" / "hierarchical_fusion_car.glb"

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

    prior_center = (prior_v.min(axis=0) + prior_v.max(axis=0)) * 0.5
    da3_canon_center = (da3_bounds_low + da3_bounds_high) * 0.5
    prior_v[:, [0, 2]] += (da3_canon_center[[0, 2]] - prior_center[[0, 2]])

    # Inverse map to world space
    v_canon = (prior_v + np.array([0.0, ground_y, 0.0])) / scale + da3_center
    v_world = v_canon @ R_canon

    # Segment classification by height and location on car:
    # - Wheels: lower 35% height (Y < 0.35)
    # - Grill/bumper: front or rear extremities (|Z| > 0.75) and lower/mid height (Y < 0.6)
    # - Smooth panels: middle body (doors, roof)
    is_wheel = prior_v[:, 1] < 0.35
    is_front_rear_detail = (np.abs(prior_v[:, 2]) > 0.75) & (prior_v[:, 1] < 0.65)
    is_high_detail = is_wheel | is_front_rear_detail

    # Vertex normals for orthogonal displacement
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

    # Segment-adaptive displacement clamping:
    # High-detail features (wheels, bumper, grill) can deform up to 0.065 to capture spokes/recesses
    # Smooth body panels (doors, roof) clamped to 0.035 for clean surfaces
    disp_mags = np.linalg.norm(norm_disp, axis=1)
    max_steps = np.where(is_high_detail, 0.065, 0.038)
    over_limit = disp_mags > max_steps
    norm_disp[over_limit] *= (max_steps[over_limit, None] / disp_mags[over_limit, None])

    deformed_v = prior_v + norm_disp

    # Adjacency for fairing
    edges = prior.edges_unique
    adj = lil_matrix((len(prior_v), len(prior_v)), dtype=np.float32)
    for u_idx, v_idx in edges:
        adj[u_idx, v_idx] = 1.0
        adj[v_idx, u_idx] = 1.0
    adj = adj.tocsr()
    deg = np.array(adj.sum(axis=1)).ravel()

    # Blend factor
    blend_weight = np.clip(1.0 - (vertex_weights / (np.percentile(vertex_weights[observed_mask], 75) + 1e-6)), 0.0, 1.0)
    for _ in range(4):
        neighbor_mean = (adj @ deformed_v) / np.maximum(deg[:, None], 1.0)
        transition_mask = (blend_weight > 0.05) & (blend_weight < 0.95)
        deformed_v[transition_mask] = 0.5 * deformed_v[transition_mask] + 0.5 * neighbor_mean[transition_mask]

    # Segment-aware Taubin fairing:
    # Stronger on smooth body panels, gentle on high-detail wheels/grill
    lmbda_base = 0.28
    mu_base = -0.30
    for _ in range(4):
        lap = (adj @ deformed_v) / np.maximum(deg[:, None], 1.0) - deformed_v
        step_factor = np.where(is_high_detail, 0.5, 1.0)[:, None]
        deformed_v += (lmbda_base * step_factor) * lap
        lap2 = (adj @ deformed_v) / np.maximum(deg[:, None], 1.0) - deformed_v
        deformed_v += (mu_base * step_factor) * lap2

    deformed_v[:, 1] -= deformed_v[:, 1].min()

    # Create mesh
    fused_mesh = trimesh.Trimesh(vertices=deformed_v, faces=prior.faces, process=True)
    parts = fused_mesh.split(only_watertight=False)
    if parts:
        fused_mesh = max(parts, key=lambda p: len(p.faces))
    trimesh.repair.fill_holes(fused_mesh)
    trimesh.repair.fix_normals(fused_mesh)

    fused_mesh.export(str(output_glb))
    print(f"Exported hierarchical fused mesh to {output_glb} in {time.time() - t0:.2f}s")
    print(f"  Watertight: {fused_mesh.is_watertight}")
    print(f"  Vertices: {len(fused_mesh.vertices)}, Faces: {len(fused_mesh.faces)}")

    # Shaded render
    render_shaded(fused_mesh, ROOT / "output/verification/hierarchical_fusion_car_shaded.png")


def render_shaded(mesh, out_png):
    fig = plt.figure(figsize=(18, 5))
    step = max(1, len(mesh.faces) // 20000)
    f = mesh.faces[::step]
    used_v_idx = np.unique(f)
    v_map = {old: new for new, old in enumerate(used_v_idx)}
    f_remap = np.vectorize(v_map.get)(f)
    v = mesh.vertices[used_v_idx]

    angles = [(20, -45, 'Front 3/4 View'), (20, -135, 'Rear 3/4 View'), (10, 0, 'Side View'), (85, -90, 'Top View')]
    for i, (elev, azim, name) in enumerate(angles):
        ax = fig.add_subplot(1, 4, i + 1, projection='3d')
        ax.plot_trisurf(v[:, 0], v[:, 2], f_remap, v[:, 1], cmap='Blues_r', edgecolor='none', alpha=0.9)
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(name)
        ax.set_axis_off()

    fig.suptitle(f'Hierarchical Segmented Genie Fusion Car (RGB-Guided Filter + Segment-Aware Taubin)\nExtents: {np.round(mesh.extents, 2)} | Vertices: {len(mesh.vertices)} | Watertight: {mesh.is_watertight}')
    plt.tight_layout()
    fig.savefig(out_png, dpi=120)
    plt.close(fig)
    print(f"Saved shaded render to {out_png}")


if __name__ == "__main__":
    run_hierarchical_fusion()
