import sqlite3
import os
import datetime

def compile_handoff():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    db_path = os.path.join(root_dir, "brickgenius_graph.db")
    handoff_path = os.path.join(root_dir, "docs", "BRICKGENIUS_PHASE12_HANDOFF.md")
    
    # Query Database Metrics
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM LDraw_Parts")
    total_parts = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(DISTINCT model_name) FROM Build_Steps")
    total_models = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM SNOT_Techniques")
    total_snot_edges = cursor.fetchone()[0]
    
    conn.close()
    
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    handoff_content = f"""# BrickGenius Engine - Phase 12 Master Handoff
**Generated:** {timestamp}

## 1. System Architecture & Constraints (NON-NEGOTIABLE)
*   **OS:** Windows 11.
*   **Terminal:** PowerShell ONLY (chain commands strictly with `;`).
*   **Hardware Rules:** Strict 8GB GPU VRAM limit. All spatial indexing, LDraw parsing, DAG extraction, matrix transformations, and SQLite queries MUST execute exclusively in CPU RAM (NumPy/SciPy).
*   **Emulation:** `torchmcubes` replaced by `skimage`; `spconv` replaced by NumPy sparse arrays.

## 2. Current Pipeline State (Phase 12 Completed)
*   **Data Ingestion:** LDraw `.dat` primitives are recursively parsed into $4 \\times 4$ matrices.
*   **Knowledge Graph:** `brickgenius_graph.db` (SQLite) is active.
    *   Cached Part Boundaries: {total_parts} unique geometries.
    *   Ingested Models: {total_models} `.ldr` DAG sequences.
    *   SNOT Edges: {total_snot_edges} lateral snapping relationships mapped via Euclidean proximity.
*   **UI Architecture:** Tkinter is DEPRECATED. The frontend is a decoupled WebGL Three.js canvas served by a headless Python FastAPI backend (`ui/api_server.py`), prepared for an eventual Electron/WebView2 wrapper.

## 3. Next Immediate Objectives (Phase 13)
1. Initialize the generative foundation models (TRELLIS/Hunyuan3D-2) under strict VRAM management.
2. Route the output SDF/voxel meshes through the CPU-bound Knowledge Graph to match generative shapes with real-world SNOT topologies.
3. Stream the procedural assembly steps to the Three.js viewport.

## 4. Initialization Directive
*As the Lead Systems Architect, acknowledge receipt of this handoff document and await the first codebase execution prompt for Phase 13.*
"""
    
    # Ensure docs dir exists
    os.makedirs(os.path.dirname(handoff_path), exist_ok=True)
    
    with open(handoff_path, "w") as f:
        f.write(handoff_content)
        
    print(f"Master Handoff Payload successfully generated at: {handoff_path}")

if __name__ == "__main__":
    compile_handoff()
