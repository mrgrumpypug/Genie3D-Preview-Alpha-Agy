import sqlite3
import os
import sys
import gc

try:
    import torch
except ImportError:
    torch = None

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
if os.path.join(ROOT_DIR, "src", "backend", "generative_assembly") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT_DIR, "src", "backend", "generative_assembly"))

from src.backend.generative_assembly.ldraw_parser import parse_ldraw_to_glb, process_and_export_ldraw

def batch_bake_glbs():
    db_path = os.path.join(ROOT_DIR, "brickgenius_graph.db")
    if not os.path.exists(db_path):
        print(f"[!] Database not found at {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT part_id FROM Build_Steps")
    unique_parts = [row[0] for row in cursor.fetchall()]
    conn.close()

    print(f"[*] Baking {len(unique_parts)} unique GLB geometries for WebGL...")
    for part in unique_parts:
        # Clean the filename string for the export path
        clean_name = part.lower().replace('\\', '/').split('/')[-1].replace('.dat', '')
        glb_path = os.path.join(ROOT_DIR, "public", "ldraw_meshes", f"{clean_name}.glb")
        
        if not os.path.exists(glb_path):
            try:
                parse_ldraw_to_glb(part)
                print(f"  [+] Successfully baked: {clean_name}.glb")
            except Exception as e:
                print(f"[!] Failed to bake {part}: {e}")
        else:
            print(f"  [.] Already exists: {clean_name}.glb")
        
        # Strict VRAM Protection loop
        gc.collect()
        if torch is not None and torch.cuda.is_available():
            torch.cuda.empty_cache()
            
    print("[+] Mass asset baking complete.")

if __name__ == "__main__":
    batch_bake_glbs()
