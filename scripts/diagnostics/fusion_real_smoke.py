"""Explicit GPU acceptance on the preserved four-photo van. Does not launch/stop the app."""
from pathlib import Path
import sys
import argparse
import uuid
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.isolated_worker import run_isolated

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--texture", action="store_true")
    parser.add_argument("--previous-state")
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    inputs = ROOT/"output/verification/car-inputs-20261001"
    photos = sorted(map(str, inputs.glob("*.jpg")))
    masks = sorted(map(str, inputs.glob("cutout-*.png")))
    assert len(photos) == len(masks) == 4
    result = run_isolated("genie3d_api.fusion_pipeline:run_hybrid_reconstruction",
        args=[photos, args.output or str(ROOT/"output/verification"/(str(uuid.uuid4())+".glb"))],
        kwargs=dict(mask_paths=masks, seed=0, steps=20, octree_res=128, generate_texture=args.texture,
                    previous_state=args.previous_state),
        log=lambda m: print(m, flush=True), timeout_s=1800)
    print({k:result[k] for k in ("pipeline", "mesh_vertices", "mesh_watertight", "warnings", "elapsed_seconds")})
