import sys
from pathlib import Path
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]

def test_orientation():
    # Load cameras from ab_results.json
    import json
    res = json.load(open(ROOT / "output/verification/da3-raypose-ab/ab_results.json"))
    # In ab_results, we have mean_up_world for camdec@504:as_is
    up_world = np.array(res["camdec@504:as_is"]["mean_up_world"], dtype=np.float64)
    up_world = up_world / np.linalg.norm(up_world)
    print(f"Detected world UP vector: {up_world}")

    mesh = trimesh.load(ROOT / "output/verification/da3-raypose-ab/camdec_504.glb", force="mesh")
    print(f"Original mesh bounds:\n{mesh.bounds}")

    # Compute rotation from up_world to target_up = [0, 1, 0]
    target_up = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    v = np.cross(up_world, target_up)
    c = np.dot(up_world, target_up)
    s = np.linalg.norm(v)

    if s < 1e-6:
        if c > 0:
            R = np.eye(3)
        else:
            # 180 flip
            R = np.diag([1.0, -1.0, -1.0])
    else:
        vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
        R = np.eye(3) + vx + vx @ vx * ((1.0 - c) / (s ** 2))

    # Apply rotation
    mesh.apply_transform(trimesh.transformations.rotation_matrix(0, [0, 0, 1])) # reset
    rot_4x4 = np.eye(4)
    rot_4x4[:3, :3] = R
    mesh.apply_transform(rot_4x4)

    # Now yaw alignment in X-Z plane via PCA
    verts = mesh.vertices
    xz = verts[:, [0, 2]] - verts[:, [0, 2]].mean(axis=0)
    cov = np.cov(xz, rowvar=False)
    eigvals, eigvecs = np.linalg.eigh(cov)
    # Primary axis is the eigenvector with largest eigenvalue
    primary = eigvecs[:, 1] # [x_dir, z_dir]
    # Rotate around Y so primary aligns with X axis (angle between primary and [1, 0])
    angle = np.arctan2(primary[1], primary[0])
    yaw_rot = trimesh.transformations.rotation_matrix(-angle, [0, 1, 0])
    mesh.apply_transform(yaw_rot)

    # Ground the mesh (lowest vertex at Y=0)
    mesh.apply_translation(-mesh.bounds.mean(axis=0))
    mesh.apply_translation([0.0, -mesh.bounds[0, 1], 0.0])

    print(f"Oriented mesh bounds:\n{mesh.bounds}")
    print(f"Oriented mesh extents:\n{mesh.extents}")

    # Render 3 orthographic views: Side (X-Y), Front (Z-Y), Top (X-Z)
    fig, ax = plt.subplots(1, 3, figsize=(15, 5))
    v = mesh.vertices[:: max(1, len(mesh.vertices) // 20000)]
    
    # Side: X is length, Y is height
    ax[0].scatter(v[:, 0], v[:, 1], s=0.3, c=v[:, 2], cmap="viridis")
    ax[0].set_aspect("equal")
    ax[0].set_title("Side View (X-Y)")
    ax[0].axhline(0, color='red', linestyle='--', alpha=0.5, label='Ground')
    ax[0].legend()

    # Front: Z is width, Y is height
    ax[1].scatter(v[:, 2], v[:, 1], s=0.3, c=v[:, 0], cmap="viridis")
    ax[1].set_aspect("equal")
    ax[1].set_title("Front View (Z-Y)")
    ax[1].axhline(0, color='red', linestyle='--', alpha=0.5)

    # Top: X is length, Z is width
    ax[2].scatter(v[:, 0], v[:, 2], s=0.3, c=v[:, 1], cmap="viridis")
    ax[2].set_aspect("equal")
    ax[2].set_title("Top View (X-Z)")

    fig.suptitle(f"Car Upright & Grounded (Extents: {np.round(mesh.extents, 2)})")
    out_img = ROOT / "output/verification/da3-raypose-ab/car_oriented_preview.png"
    fig.savefig(out_img, dpi=100)
    plt.close(fig)
    print(f"Saved preview to {out_img}")

if __name__ == "__main__":
    test_orientation()
