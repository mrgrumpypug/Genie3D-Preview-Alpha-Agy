"""
End-to-end test verifying Hunyuan3D 2.1 3D mesh generation.
"""
import os
import sys
import time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "Hunyuan3D"))

from genie3d_api import gen_runner

def create_test_image(path: str):
    img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Draw a colored sphere/circle with alpha
    draw.ellipse([100, 100, 412, 412], fill=(220, 50, 50, 255), outline=(255, 255, 255, 255), width=4)
    img.save(path)
    print(f"[+] Saved test image to {path}")

def run_test():
    test_img_path = str(ROOT / "test_sphere.png")
    create_test_image(test_img_path)

    print("\n[*] Submitting generation job using Hunyuan3D 2.1...")
    job_id = f"test_e2e_21_{int(time.time())}"
    job = gen_runner.submit_job(
        job_id=job_id,
        input_path=test_img_path,
        generate_texture=False,
        steps=10,
        guidance=5.0,
        octree_res=128,
        bas_relief=False,
        model_version="2.1",
    )

    last_log_count = 0
    while not job.done.is_set():
        if len(job.logs) > last_log_count:
            for line in job.logs[last_log_count:]:
                print(f"[{job.progress*100:5.1f}%] {line.strip()}")
            last_log_count = len(job.logs)
        time.sleep(0.5)

    if len(job.logs) > last_log_count:
        for line in job.logs[last_log_count:]:
            print(f"[{job.progress*100:5.1f}%] {line.strip()}")

    print("\n[+] Job completed!")
    if job.error:
        print(f"[ERROR] Job failed with error: {job.error}")
        sys.exit(1)

    print(f"[+] Output mesh path: {job.output_path}")
    assert job.output_path is not None, "Output path should not be None"
    assert os.path.exists(job.output_path), f"Output file does not exist: {job.output_path}"
    file_size = os.path.getsize(job.output_path)
    print(f"[+] Output mesh size: {file_size:,} bytes")
    assert file_size > 1000, f"Output mesh file too small: {file_size} bytes"

    print("\n[SUCCESS] Hunyuan3D 2.1 end-to-end generation succeeded!")

if __name__ == "__main__":
    run_test()
