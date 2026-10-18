"""Offline CUDA smoke test for the app's low-memory UV paint path."""

import gc
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Verification must not initiate a multi-gigabyte model download.
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import trimesh
from PIL import Image, ImageDraw

from genie3d_api.gen_runner import load_texture_pipeline, validate_textured_glb


def main() -> int:
    output_dir = ROOT / "output" / "verification" / "uv-texture"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "synthetic-textured.glb"

    image = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((70, 45, 442, 470), fill=(42, 128, 220, 255))
    draw.ellipse((175, 155, 235, 215), fill=(245, 245, 245, 255))
    draw.ellipse((277, 155, 337, 215), fill=(245, 245, 245, 255))

    mesh = trimesh.creation.icosphere(subdivisions=2, radius=1.0)
    pipeline = None
    try:
        pipeline = load_texture_pipeline(log_fn=lambda message: print(message, flush=True))
        textured_mesh = pipeline(mesh, image=image)
        textured_mesh.export(output_path)
        summary = validate_textured_glb(str(output_path))
        print(json.dumps({"output": str(output_path), **summary}, indent=2), flush=True)
        return 0
    finally:
        pipeline = None
        gc.collect()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                torch.cuda.ipc_collect()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
