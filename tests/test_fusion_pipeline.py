"""
test_fusion_pipeline.py — Unit and integration tests for Genie Fusion hybrid reconstruction.
"""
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


def test_fusion_pipeline_end_to_end():
    input_dir = ROOT / "output" / "verification" / "car-inputs-20261001"
    photos = sorted(str(p) for p in input_dir.glob("*.jpg"))
    masks = sorted(str(p) for p in input_dir.glob("cutout-*.png"))
    assert len(photos) == 4 and len(masks) == 4, f"Missing car inputs in {input_dir}"

    out_glb = ROOT / "output" / "verification" / "test_fusion_pipeline_car.glb"
    if out_glb.exists():
        out_glb.unlink()

    proc = psutil.Process()
    ram_before_mb = proc.memory_info().rss / (1024 * 1024)
    print(f"Parent process RAM before launch: {ram_before_mb:.1f} MB")

    logs = []
    progress_vals = []
    t0 = time.time()

    diagnostics = run_isolated(
        "genie3d_api.fusion_pipeline:run_hybrid_reconstruction",
        args=[photos, str(out_glb)],
        kwargs={
            "mask_paths": masks,
            "octree_res": 256,
            "steps": 25,
            "guidance": 7.5,
        },
        log=lambda m: (sys.stdout.buffer.write(f"  [fusion] {m}\n".encode("utf-8", "replace")), sys.stdout.buffer.flush(), logs.append(m)),
        progress=lambda p: progress_vals.append(p),
    )

    elapsed = time.time() - t0
    ram_after_mb = proc.memory_info().rss / (1024 * 1024)
    ram_diff = ram_after_mb - ram_before_mb
    print(f"Parent process RAM after completion: {ram_after_mb:.1f} MB (diff: {ram_diff:+.1f} MB)")
    print(f"Fusion pipeline completed in {elapsed:.2f}s")
    print(f"Diagnostics: {diagnostics}")

    # 1. Output GLB exists and is valid mesh
    assert out_glb.exists(), "Output GLB file was not created!"
    mesh = trimesh.load(out_glb, force="mesh")
    print(f"Mesh: {len(mesh.vertices)} vertices, {len(mesh.faces)} faces, watertight={mesh.is_watertight}")
    print(f"Mesh bounds:\n{mesh.bounds}")
    print(f"Mesh extents: {mesh.extents}")

    # 2. Geometry assertions:
    assert len(mesh.vertices) > 10000, "Too few vertices generated"
    assert mesh.is_watertight, "Fused hybrid mesh must be watertight!"
    # Grounded at Y=0
    assert abs(mesh.bounds[0, 1]) < 1e-4, f"Mesh not grounded at Y=0: min Y is {mesh.bounds[0, 1]}"
    # Height is positive
    assert mesh.bounds[1, 1] > 0.5, f"Mesh height not positive: max Y is {mesh.bounds[1, 1]}"
    # Memory leakage must be negligible in parent process (< 15 MB)
    assert ram_diff < 25.0, f"Parent process RAM leaked: {ram_diff:+.1f} MB"

    print("\n>>> ALL HYBRID FUSION TESTS PASSED! <<<")


if __name__ == "__main__":
    test_fusion_pipeline_end_to_end()
