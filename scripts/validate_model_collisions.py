import os
import sys
import numpy as np

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
if os.path.join(ROOT_DIR, "src", "backend", "generative_assembly") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT_DIR, "src", "backend", "generative_assembly"))

from src.backend.generative_assembly.ldraw_parser import generate_instanced_matrices, resolve_ldraw_path, parse_ldraw_recursive

PART_MESH_CACHE = {}

def get_part_mesh(part_id: str):
    clean_id = part_id.lower().replace(".dat", "")
    if clean_id in PART_MESH_CACHE:
        return PART_MESH_CACHE[clean_id]
    
    file_path = resolve_ldraw_path(f"{clean_id}.dat")
    if not file_path or not os.path.exists(file_path):
        return None
    
    mesh = parse_ldraw_recursive(file_path, np.eye(4, dtype=np.float64))
    PART_MESH_CACHE[clean_id] = mesh
    return mesh

def check_model_collisions(model_name: str):
    file_path = resolve_ldraw_path(model_name)
    if not file_path:
        print(f"File {model_name} not found.")
        return
    
    instances = generate_instanced_matrices(file_path)
    print(f"\n=======================================================")
    print(f" Checking Collisions for: {model_name} ({len(instances)} parts)")
    print(f"=======================================================")
    
    boxes = []
    for idx, inst in enumerate(instances):
        pid = inst["part_id"]
        mesh = get_part_mesh(pid)
        if mesh is None or len(mesh.vertices) == 0:
            continue
        
        # inst["matrix"] is 16 elements col major for WebGL
        col_maj = np.array(inst["matrix"]).reshape(4, 4).T
        
        # Transform mesh vertices by WebGL instance matrix
        verts = np.dot(mesh.vertices * np.array([0.004, -0.004, -0.004]), col_maj[:3, :3].T) + col_maj[:3, 3]
        
        min_b = np.min(verts, axis=0)
        max_b = np.max(verts, axis=0)
        
        boxes.append({
            "idx": idx + 1,
            "part_id": pid,
            "min": min_b,
            "max": max_b,
            "center": (min_b + max_b) / 2.0
        })

    # Pairwise bounding box intersection test
    collisions = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            b1 = boxes[i]
            b2 = boxes[j]
            
            # Shrink bounding box by 1mm (0.001) to ignore touching flush faces
            overlap_min = np.maximum(b1["min"] + 0.0005, b2["min"] + 0.0005)
            overlap_max = np.minimum(b1["max"] - 0.0005, b2["max"] - 0.0005)
            
            if np.all(overlap_max > overlap_min):
                overlap_volume = np.prod(overlap_max - overlap_min)
                if overlap_volume > 1e-9:
                    collisions.append((b1, b2, overlap_volume))

    if collisions:
        print(f"[!] FOUND {len(collisions)} COLLIDING / FUSED PART PAIRS:")
        for b1, b2, vol in collisions[:15]:
            print(f"  - Part #{b1['idx']} ({b1['part_id']}) overlaps with Part #{b2['idx']} ({b2['part_id']}) | Overlap Vol: {vol:.2e}")
    else:
        print(f"[OK] ZERO COLLISIONS! All parts are physically distinct and flush.")


if __name__ == "__main__":
    check_model_collisions("car.ldr")
    check_model_collisions("pyramid.ldr")
    check_model_collisions("space_cruiser.ldr")
    check_model_collisions("speedster.mpd")
    check_model_collisions("house_facade.ldr")
