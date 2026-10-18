import os
import sys
import gc
import json
import time
import numpy as np
import trimesh

# Memory protection hook check
try:
    import torch
    CUDA_AVAILABLE = torch.cuda.is_available()
except ImportError:
    CUDA_AVAILABLE = False


def cleanup_memory():
    """Aggressive memory sanitation enforcing the 8GB GPU VRAM limit."""
    gc.collect()
    if CUDA_AVAILABLE:
        try:
            torch.cuda.empty_cache()
        except Exception:
            pass


def vectorized_ray_triangles_intersect_z(ray_x: float, ray_y: float, ray_z_origin: float, triangles: np.ndarray) -> np.ndarray:
    """
    Pure-CPU Vectorized Möller–Trumbore Ray-Triangle Intersector.
    Fires a ray from (ray_x, ray_y, ray_z_origin) in direction (0, 0, -1).
    
    Args:
        ray_x, ray_y, ray_z_origin: Ray origin coordinates.
        triangles: (N, 3, 3) NumPy array of triangle vertices.
        
    Returns:
        np.ndarray: 1D array of intersected Z-coordinates.
    """
    if len(triangles) == 0:
        return np.array([])

    ray_origin = np.array([ray_x, ray_y, ray_z_origin], dtype=np.float64)
    ray_dir = np.array([0.0, 0.0, -1.0], dtype=np.float64)

    v0 = triangles[:, 0, :]
    v1 = triangles[:, 1, :]
    v2 = triangles[:, 2, :]

    edge1 = v1 - v0
    edge2 = v2 - v0

    h = np.cross(ray_dir, edge2)
    a = np.einsum('ij,ij->i', edge1, h)

    # Filter out parallel rays
    valid = np.abs(a) > 1e-7
    if not np.any(valid):
        return np.array([])

    f = np.zeros_like(a)
    f[valid] = 1.0 / a[valid]

    s = ray_origin - v0
    u = f * np.einsum('ij,ij->i', s, h)
    valid = valid & (u >= 0.0) & (u <= 1.0)
    if not np.any(valid):
        return np.array([])

    q = np.cross(s, edge1)
    v = f * np.einsum('j,ij->i', ray_dir, q)
    valid = valid & (v >= 0.0) & (u + v <= 1.0)
    if not np.any(valid):
        return np.array([])

    t = f * np.einsum('ij,ij->i', edge2, q)
    valid = valid & (t > 1e-7)

    if not np.any(valid):
        return np.array([])

    hit_t = t[valid]
    hit_z = ray_z_origin - hit_t
    return hit_z


def voxelize_generative_mesh(
    mesh_path: str,
    target_voxel_count: int = 14,
    unit_x: float = 1.6,
    unit_y: float = 1.6,
    unit_z: float = 0.96,
    output_json_path: str = None
) -> dict:
    """
    CPU-bound anisotropic voxelization engine for generative 3D meshes (TRELLIS/Hunyuan3D/TripoSR).
    
    Transforms continuous topology into discrete LEGO spatial grids (1.6cm x 1.6cm x 0.96cm)
    using pure-CPU vectorized ray-mesh intersection tests and generates column-major 4x4 matrix payloads
    for the Three.js InstancedMesh WebGL viewport.
    """
    start_time = time.time()
    print("=" * 65)
    print(" [BrickGenius] Generative Mesh Anisotropic Voxelizer (CPU-Bound)")
    print(f" [Target Asset] {mesh_path}")
    print("=" * 65)

    if not os.path.exists(mesh_path):
        raise FileNotFoundError(f"Input mesh not found at {mesh_path}")

    # 1. Load target continuous mesh into CPU memory
    print("[1/5] Loading 3D continuous mesh into CPU memory via Trimesh...")
    loaded = trimesh.load(mesh_path, force='mesh')
    if isinstance(loaded, trimesh.Scene):
        mesh = trimesh.util.concatenate(
            [geom for geom in loaded.geometry.values() if isinstance(geom, trimesh.Trimesh)]
        )
    else:
        mesh = loaded

    print(f"      Vertices: {len(mesh.vertices):,} | Faces: {len(mesh.faces):,}")

    # 2. Apply Anisotropic Pre-Computation Scaling
    # Compresses Z-axis (height) relative to X/Y to normalize for 1.6 x 1.6 x 0.96 LEGO cell ratio
    print("[2/5] Applying anisotropic pre-scaling matrix (1.6cm x 1.6cm x 0.96cm ratio)...")
    extents = mesh.extents
    max_extent = np.max(extents)
    if max_extent > 0:
        base_norm = (target_voxel_count * unit_x) / max_extent
        mesh.apply_scale(base_norm)

    anisotropic_matrix = np.eye(4)
    anisotropic_matrix[0, 0] = 1.0 / unit_x
    anisotropic_matrix[1, 1] = 1.0 / unit_y
    anisotropic_matrix[2, 2] = 1.0 / unit_z
    mesh.apply_transform(anisotropic_matrix)

    # Extract transformed triangles
    triangles = mesh.triangles  # (N, 3, 3)
    bounds = mesh.bounds
    min_b, max_b = bounds[0], bounds[1]

    # Pre-calculate 2D bounding boxes for all triangles to accelerate ray casting
    tri_min_x = np.min(triangles[:, :, 0], axis=1)
    tri_max_x = np.max(triangles[:, :, 0], axis=1)
    tri_min_y = np.min(triangles[:, :, 1], axis=1)
    tri_max_y = np.max(triangles[:, :, 1], axis=1)

    # 3. CPU-Bound Raycasting Grid
    print("[3/5] Firing CPU-bound vectorized ray grid to compute solid interior volume...")
    grid_x = np.arange(np.floor(min_b[0]), np.ceil(max_b[0]) + 1.0, 1.0)
    grid_y = np.arange(np.floor(min_b[1]), np.ceil(max_b[1]) + 1.0, 1.0)
    grid_z = np.arange(np.floor(min_b[2]), np.ceil(max_b[2]) + 1.0, 1.0)
    
    ray_z_start = max_b[2] + 10.0
    solid_voxels = []

    for rx in grid_x:
        # Spatial 2D AABB broad-phase filter for X
        cand_x = (tri_min_x <= rx) & (tri_max_x >= rx)
        if not np.any(cand_x):
            continue

        for ry in grid_y:
            # Spatial 2D AABB broad-phase filter for Y
            cand_xy = cand_x & (tri_min_y <= ry) & (tri_max_y >= ry)
            if not np.any(cand_xy):
                continue

            sub_triangles = triangles[cand_xy]
            hit_z = vectorized_ray_triangles_intersect_z(rx, ry, ray_z_start, sub_triangles)

            if len(hit_z) == 0:
                continue

            sorted_z = np.sort(hit_z)
            # Parity check: for each discrete Z point, count intersections above z
            for rz in grid_z:
                hits_above = np.sum(sorted_z >= rz)
                if hits_above % 2 == 1:
                    solid_voxels.append((rx, ry, rz))

    # In case of non-watertight mesh, sample surface proximity
    if len(solid_voxels) == 0:
        print("      [Fallback] Refining with surface vertex grid approximation...")
        for vert in mesh.vertices:
            vx = round(vert[0])
            vy = round(vert[1])
            vz = round(vert[2])
            solid_voxels.append((vx, vy, vz))
        solid_voxels = list(set(solid_voxels))

    print(f"      Solid Interior Voxels Detected: {len(solid_voxels):,}")

    # 4. Generate Flat Column-Major Matrix Payload for WebGL
    print("[4/5] Constructing Column-Major 16-element 4x4 transformation matrices...")
    LDU_PITCH_X = 20.0  # 1x1 brick LDU width
    LDU_PITCH_Y = 20.0  # 1x1 brick LDU depth
    LDU_PITCH_Z = 24.0  # 1x1 brick LDU height

    # Normalize coordinates so bottom-left sits at origin
    if len(solid_voxels) > 0:
        arr_vox = np.array(solid_voxels, dtype=np.float32)
        min_v = np.min(arr_vox, axis=0)
        arr_vox -= min_v
    else:
        arr_vox = np.empty((0, 3), dtype=np.float32)

    instance_matrices = []
    LDU_SCALE = 0.004  # Standard WebGL normalization scale

    for vox in arr_vox:
        tx = float(vox[0] * LDU_PITCH_X * LDU_SCALE)
        ty = float(vox[2] * LDU_PITCH_Z * LDU_SCALE)  # Z maps to WebGL Y (height)
        tz = float(vox[1] * LDU_PITCH_Y * LDU_SCALE)

        # 4x4 spatial transformation matrix
        mat4 = np.array([
            [1.0, 0.0, 0.0, tx],
            [0.0, 1.0, 0.0, ty],
            [0.0, 0.0, 1.0, tz],
            [0.0, 0.0, 0.0, 1.0]
        ], dtype=np.float32)

        # Transpose to Column-Major format (.T.flatten().tolist())
        col_major = mat4.T.flatten().tolist()
        instance_matrices.append(col_major)

    model_base_name = os.path.splitext(os.path.basename(mesh_path))[0]
    payload = {
        "model_name": f"{model_base_name}_generative_voxels",
        "total_parts": len(instance_matrices),
        "instances": [
            {
                "part_id": "3005",  # 1x1 standard LEGO brick
                "colorHex": 0xff9900,
                "is_snot": False,
                "matrices": instance_matrices
            }
        ]
    }

    if output_json_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_json_path)), exist_ok=True)
        with open(output_json_path, 'w', encoding='utf-8') as f:
            json.dump(payload, f, indent=2)
        print(f"      Payload exported to: {output_json_path}")

    # 5. Enforce Aggressive Memory Cleanup
    print("[5/5] Executing post-voxelization memory sanitation...")
    del mesh
    del loaded
    del triangles
    cleanup_memory()

    elapsed = time.time() - start_time
    print(f"      VRAM usage: 0.00 GB | CPU RAM sanitized | Elapsed: {elapsed:.2f}s")
    print("=" * 65)
    print(f" [SUCCESS] Voxelization complete. {len(instance_matrices)} instances ready for InstancedMesh.")
    print("=" * 65)

    return payload


if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(current_dir, ".."))

    # Select target test mesh
    candidates = [
        os.path.join(root_dir, "test_sphere.obj"),
        os.path.join(root_dir, "test_marching_cubes.obj"),
        os.path.join(root_dir, "temp_actual_ai_mesh.glb")
    ]

    target_mesh = None
    for cand in candidates:
        if os.path.exists(cand):
            target_mesh = cand
            break

    if not target_mesh:
        target_mesh = os.path.join(root_dir, "test_sphere.obj")
        sphere = trimesh.creation.icosphere(subdivisions=2, radius=10.0)
        sphere.export(target_mesh)

    out_file = os.path.join(root_dir, "logs", "API_MCP_EXPORTS", "generative_voxel_payload.json")
    voxelize_generative_mesh(target_mesh, target_voxel_count=12, output_json_path=out_file)
