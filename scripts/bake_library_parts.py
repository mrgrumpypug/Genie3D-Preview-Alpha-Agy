import os
import sys
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
if os.path.join(ROOT_DIR, "src", "backend", "generative_assembly") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT_DIR, "src", "backend", "generative_assembly"))

from src.backend.generative_assembly.ldraw_parser import parse_ldraw_to_glb, resolve_ldraw_path

OUTPUT_DIR = os.path.join(ROOT_DIR, "public", "ldraw_meshes")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def bake_part(clean_id: str) -> tuple:
    out_file = os.path.join(OUTPUT_DIR, f"{clean_id}.glb")
    if os.path.exists(out_file) and os.path.getsize(out_file) > 0:
        return clean_id, "ALREADY_CACHED"
    
    file_path = resolve_ldraw_path(f"{clean_id}.dat") or resolve_ldraw_path(clean_id)
    if not file_path or not os.path.exists(file_path):
        return clean_id, "NOT_FOUND"

    try:
        parse_ldraw_to_glb(clean_id)
        return clean_id, "SUCCESS"
    except Exception as e:
        return clean_id, f"ERROR: {e}"

def batch_bake_all_referenced_parts(max_workers: int = 8):
    report_path = os.path.join(ROOT_DIR, "datasets", "missing_parts_report.json")
    if not os.path.exists(report_path):
        from src.backend.generative_assembly.parts_audit import audit_omr_dataset
        audit_omr_dataset()

    with open(report_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Collect all unique parts across all models
    all_parts = set()
    for m, info in data.get("models", {}).items():
        pass

    # Read from SQLite database Build_Steps to get the exact parts needed
    import sqlite3
    db_path = os.path.join(ROOT_DIR, "brickgenius_graph.db")
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("SELECT DISTINCT part_id FROM Build_Steps")
        for row in c.fetchall():
            clean = row[0].lower().replace('.dat', '').replace('\\', '/').split('/')[-1]
            all_parts.add(clean)
        conn.close()

    parts_list = sorted(list(all_parts))
    print(f"Starting batch GLB baking for {len(parts_list)} unique parts using {max_workers} worker threads...")

    success_cnt = 0
    cached_cnt = 0
    fail_cnt = 0

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(bake_part, p): p for p in parts_list}
        for future in as_completed(futures):
            p, status = future.result()
            if status == "SUCCESS":
                success_cnt += 1
            elif status == "ALREADY_CACHED":
                cached_cnt += 1
            else:
                fail_cnt += 1

    print(f"\n=======================================================")
    print(f"               GLB BAKING SUMMARY                      ")
    print(f"=======================================================")
    print(f"Total Unique Parts Targeted: {len(parts_list)}")
    print(f"Successfully Baked:          {success_cnt}")
    print(f"Already Cached:              {cached_cnt}")
    print(f"Failed / Missing in Library: {fail_cnt}")
    print(f"Total Available GLBs on Disk: {len(os.listdir(OUTPUT_DIR))}")
    print(f"=======================================================\n")

if __name__ == "__main__":
    batch_bake_all_referenced_parts()
