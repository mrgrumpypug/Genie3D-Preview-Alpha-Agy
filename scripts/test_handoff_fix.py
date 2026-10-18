"""
test_handoff_fix.py - Submits fce9b8df_input.png to Genie3D backend and evaluates intermediate handoff and 3D mesh output.
"""
import os
import sys
import json
import time
import requests
import trimesh
import numpy as np
from PIL import Image

API_BASE = "http://127.0.0.1:8765"
INPUT_IMG = "output/fce9b8df_input.png"

def run_test():
    print("=" * 60)
    print("1. Submitting test generation to Genie 3D API...")
    print("=" * 60)
    
    if not os.path.exists(INPUT_IMG):
        print(f"Error: {INPUT_IMG} does not exist.")
        sys.exit(1)
        
    with open(INPUT_IMG, "rb") as f:
        files = {"image": ("fce9b8df_input.png", f, "image/png")}
        data = {
            "steps": 25,
            "guidance": 7.5,
            "octree_res": 256,
            "generate_texture": False,
            "bas_relief": False,
            "model_version": "2.1",
        }
        res = requests.post(f"{API_BASE}/generate", files=files, data=data)
        
    if res.status_code != 200:
        print(f"Failed to submit job: {res.status_code} {res.text}")
        sys.exit(1)
        
    job_id = res.json()["job_id"]
    print(f"Job queued successfully: {job_id}")
    
    print("\n" + "=" * 60)
    print("2. Streaming SSE status events...")
    print("=" * 60)
    
    s = requests.Session()
    response = s.get(f"{API_BASE}/status/{job_id}", stream=True)
    
    last_log = ""
    for line in response.iter_lines():
        if line:
            decoded = line.decode('utf-8')
            if decoded.startswith("data: "):
                event = json.loads(decoded[6:])
                progress = event.get("progress", 0.0)
                log = event.get("log", "").strip()
                done = event.get("done", False)
                error = event.get("error")
                
                if log and log != last_log:
                    print(f"[{progress*100:5.1f}%] {log}")
                    last_log = log
                    
                if done:
                    if error:
                        print(f"\n[ERROR] Generation failed: {error}")
                        sys.exit(1)
                    print(f"\n[100.0%] Done! Output GLB: {event.get('output_path')}")
                    break

    print("\n" + "=" * 60)
    print("3. Inspecting dumped debug images...")
    print("=" * 60)
    
    debug_raw = "_debug_hunyuan_raw.png"
    debug_in = "_debug_hunyuan_in.png"
    debug_comp = "_debug_hunyuan_in_composite.png"
    
    for p in [debug_raw, debug_in, debug_comp]:
        if os.path.exists(p):
            im = Image.open(p)
            print(f"  [OK] {p}: format={im.format}, size={im.size}, mode={im.mode}")
        else:
            print(f"  [MISSING] {p}")
            
    # Audit _debug_hunyuan_in.png properties
    in_img = Image.open(debug_in)
    in_arr = np.array(in_img)
    alpha = in_arr[:, :, 3]
    bbox = in_img.getbbox()
    print(f"  Formatted image bbox: {bbox} on {in_img.size} canvas")
    
    # Check bottom margin
    y_max = bbox[3]
    bottom_margin = in_img.size[1] - y_max
    print(f"  Bottom clear margin beneath character feet: {bottom_margin} px")
    assert bottom_margin >= 15, f"Expected at least 15px margin below feet, got {bottom_margin}"
    
    # Check low-alpha noise outside subject bounding box (in bottom margin)
    bottom_slice = alpha[y_max:, :]
    low_alpha_noise = np.count_nonzero(bottom_slice > 0)
    print(f"  Spurious noise pixels below subject in bottom margin: {low_alpha_noise}")
    assert low_alpha_noise == 0, f"Expected 0 pixels in bottom margin, got {low_alpha_noise}"
    
    print("\n" + "=" * 60)
    print("4. Inspecting output 3D mesh geometry...")
    print("=" * 60)
    
    glb_path = f"output/{job_id}.glb"
    mesh = trimesh.load(glb_path, force="mesh")
    v = np.array(mesh.vertices)
    
    print(f"  Mesh vertices: {len(v):,}")
    print(f"  Mesh faces:    {len(mesh.faces):,}")
    print(f"  Bounds: min={mesh.bounds[0]}, max={mesh.bounds[1]}")
    print(f"  Extents (dx, dy, dz): {mesh.extents}")
    
    # Check for flat plane at bottom
    y_min = v[:, 1].min()
    flat_verts = np.isclose(v[:, 1], y_min, atol=0.01)
    flat_count = np.count_nonzero(flat_verts)
    flat_ratio = flat_count / len(v)
    print(f"  y_min: {y_min:.4f}")
    print(f"  Vertices on bottom plane (atol=0.01): {flat_count:,} ({flat_ratio*100:.2f}%)")
    print(f"  (Comparison: previous buggy output had 65,055 bottom vertices = 40.0% of mesh)")
    
    # Assertions
    assert flat_ratio < 0.05, f"Flat ground plane detected! {flat_ratio*100:.1f}% vertices at y_min"
    assert mesh.extents[1] > 1.2, f"Character vertical height too small ({mesh.extents[1]:.2f}), still squashed!"
    
    print("\n" + "=" * 60)
    print("SUCCESS: Intermediate handoff formatting verified! No flat canvas base produced.")
    print("=" * 60)

if __name__ == "__main__":
    run_test()
