import os
import sys
import time
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

def generate_hunyuan_prior():
    input_path = ROOT / "output" / "verification" / "car-inputs-20261001" / "cutout-0.png"
    out_path = ROOT / "output" / "verification" / "hunyuan_car_prior.glb"

    print(f"Loading input cutout from: {input_path}")
    raw_img = Image.open(input_path).convert("RGBA")
    
    from genie3d_api.gen_runner import format_image_for_hunyuan, get_pipeline
    formatted = format_image_for_hunyuan(raw_img, target_size=512, target_ratio=0.88, alpha_threshold=16)

    print("Loading Hunyuan 3D 2.1 pipeline...")
    t0 = time.time()
    pipeline = get_pipeline(model_version="2.1", log_fn=print)
    print(f"Pipeline ready in {time.time() - t0:.2f}s. Generating mesh (30 steps, guidance 7.5, octree 256)...")

    t1 = time.time()
    mesh = pipeline(
        image=formatted,
        num_inference_steps=30,
        guidance_scale=7.5,
        octree_resolution=256,
    )[0]
    print(f"Mesh generated in {time.time() - t1:.2f}s!")

    mesh.export(str(out_path))
    print(f"Exported prior mesh to: {out_path}")

    import trimesh
    loaded = trimesh.load(out_path, force="mesh")
    print(f"Prior mesh stats: {len(loaded.vertices)} vertices, {len(loaded.faces)} faces, watertight: {loaded.is_watertight}")
    print(f"Bounds:\n{loaded.bounds}")
    print(f"Extents: {loaded.extents}")

if __name__ == "__main__":
    generate_hunyuan_prior()
