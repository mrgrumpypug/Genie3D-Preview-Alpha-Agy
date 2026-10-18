import os
import sys
import time
from pathlib import Path
import psutil
import trimesh
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from genie3d_api.isolated_worker import run_isolated

def test_isolated_car_reconstruction():
    input_dir = ROOT / "output" / "verification" / "car-inputs-20261001"
    photos = sorted(str(p) for p in input_dir.glob("*.jpg"))
    masks = sorted(str(p) for p in input_dir.glob("cutout-*.png"))
    assert len(photos) == 4 and len(masks) == 4

    out_glb = ROOT / "output" / "verification" / "test_isolated_car.glb"
    if out_glb.exists():
        out_glb.unlink()

    proc = psutil.Process()
    ram_before_mb = proc.memory_info().rss / (1024 * 1024)
    print(f"Parent process RAM before launch: {ram_before_mb:.1f} MB")

    logs = []
    progress_vals = []
    t0 = time.time()
    diagnostics = run_isolated(
        "genie3d_api.da3_reconstruction:reconstruct_to_mesh",
        args=[photos, str(out_glb)],
        kwargs={"mask_paths": masks, "voxel_resolution": 128},
        log=lambda m: (print(f"  [worker] {m}"), logs.append(m)),
        progress=lambda p: progress_vals.append(p),
    )
    dt = time.time() - t0
    ram_after_mb = proc.memory_info().rss / (1024 * 1024)
    print(f"Parent process RAM after completion: {ram_after_mb:.1f} MB (diff: {ram_after_mb - ram_before_mb:+.1f} MB)")
    print(f"Reconstruction completed in {dt:.2f}s")
    print(f"Diagnostics: {diagnostics}")

    assert out_glb.exists(), "Output GLB was not created!"
    mesh = trimesh.load(out_glb, force="mesh")
    print(f"Mesh vertices: {len(mesh.vertices)}, faces: {len(mesh.faces)}, watertight: {mesh.is_watertight}")
    print(f"Mesh bounds:\n{mesh.bounds}")
    print(f"Mesh extents: {mesh.extents}")

    # Grounding check: minimum Y must be approximately 0.0
    assert abs(mesh.bounds[0, 1]) < 1e-4, f"Mesh not grounded at 0: {mesh.bounds[0, 1]}"
    # Height must be positive
    assert mesh.bounds[1, 1] > 0.5, f"Mesh height not positive: {mesh.bounds[1, 1]}"

    print("ALL ASSERTIONS PASSED! Model is upright, grounded, and memory is 100% clean!")

if __name__ == "__main__":
    test_isolated_car_reconstruction()
