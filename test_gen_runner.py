import asyncio
import numpy as np
from PIL import Image
from genie3d_api import gen_runner

# Create dummy input image
print("Creating dummy input image...")
img = np.zeros((512, 512, 4), dtype=np.uint8)
img[:, :, 3] = 255 # alpha
Image.fromarray(img).save("dummy_input.png")

print("Running job...")
job = gen_runner.submit_job(
    job_id="test_job_123",
    input_path="dummy_input.png",
    generate_texture=False,
    steps=20,
    guidance=7.5,
    octree_res=256,
    bas_relief=True,
    bas_relief_scale=0.015,
    enhancement_mode="normal_transplant",
    integration_method="wei_klette",
    wk_lambda=0.5,
    wk_mu=0.5
)

job.done.wait()

print("Job done!")
if job.error:
    print(f"Error: {job.error}")

print("\n".join(job.logs))
