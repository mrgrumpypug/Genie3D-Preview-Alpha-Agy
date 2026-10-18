import os
import sys
import sqlite3
import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.abspath(os.path.join(current_dir, ".."))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)
if os.path.join(root_dir, "src", "backend", "generative_assembly") not in sys.path:
    sys.path.insert(0, os.path.join(root_dir, "src", "backend", "generative_assembly"))

import json
from src.backend.generative_assembly.ldraw_parser import (
    generate_instanced_matrices,
    parse_model_dag,
    parse_ldraw_to_glb,
    resolve_ldraw_path
)

app = FastAPI(title="BrickGenius Engine Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db_path = os.path.join(root_dir, "brickgenius_graph.db")
static_dir = os.path.join(current_dir, "static")
public_meshes_dir = os.path.join(root_dir, "public", "ldraw_meshes")
os.makedirs(public_meshes_dir, exist_ok=True)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/ldraw_meshes/{filename}")
async def get_ldraw_mesh(filename: str):
    """
    Serves a baked GLB mesh for a given part ID. If the GLB is not pre-baked,
    dynamically compiles it on-demand from the official LDraw library structure (/parts, /p).
    """
    clean_id = filename.lower().replace(".glb", "").replace(".dat", "")
    target_path = os.path.join(public_meshes_dir, f"{clean_id}.glb")

    if os.path.exists(target_path) and os.path.getsize(target_path) > 0:
        return FileResponse(target_path, media_type="model/gltf-binary")

    try:
        baked_path = parse_ldraw_to_glb(clean_id)
        if baked_path and os.path.exists(baked_path):
            return FileResponse(baked_path, media_type="model/gltf-binary")
    except Exception:
        pass

    raise HTTPException(status_code=404, detail=f"Part '{clean_id}' geometry not found in LDraw database.")

def serialize_matrices_for_webgl(numpy_matrices):
    """
    Converts a list of 4x4 NumPy arrays into a flat JSON-safe list 
    of column-major 16-element arrays for Three.js.
    """
    webgl_payload = []
    for matrix in numpy_matrices:
        flat_col_major = matrix.T.flatten().tolist()
        webgl_payload.append(flat_col_major)
    return webgl_payload

@app.get("/")
async def serve_ui():
    return FileResponse(os.path.join(static_dir, "index.html"))

@app.get("/api/health")
async def health_check():
    return {"status": "online", "engine": "BrickGenius Core Engine", "vram_budget_gb": 8.0, "ui_decoupled": True}

@app.get("/api/audit/missing_parts")
async def get_missing_parts_audit():
    """Returns the full structured parts audit report for all 200+ models."""
    report_path = os.path.join(root_dir, "datasets", "missing_parts_report.json")
    if os.path.exists(report_path):
        with open(report_path, "r", encoding="utf-8") as f:
            return json.load(f)
    from src.backend.generative_assembly.parts_audit import audit_omr_dataset
    return audit_omr_dataset()

@app.get("/api/models")
async def list_models(recent_only: bool = False, source: str = None):
    """Returns a list of all models in the taxonomy catalog (including non-downloaded ones)."""
    if not os.path.exists(db_path):
        raise HTTPException(status_code=404, detail="Database not initialized.")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    # Check if table Model_Taxonomy exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='Model_Taxonomy'")
    has_taxonomy = cursor.fetchone()
    
    models = []
    if has_taxonomy:
        cursor.execute("PRAGMA table_info(Model_Taxonomy)")
        cols = [row[1] for row in cursor.fetchall()]
        has_source = "source_engine" in cols
        
        query = """
            SELECT model_name, set_id, parent_set_id, clean_name, year, theme, subtheme, 
                   category_broad, category_medium, category_specific, build_style, custom_tags, 
                   complexity_score, is_downloaded, omr_available, omr_url
        """
        if has_source:
            query += ", source_engine, coordinate_matrix"
            
        query += " FROM Model_Taxonomy"
        
        params = []
        if source and has_source:
            sources_list = [s.strip().upper() for s in source.split(",") if s.strip()]
            if sources_list:
                placeholders = ",".join(["?"] * len(sources_list))
                query += f" WHERE source_engine IN ({placeholders})"
                params.extend(sources_list)
                
        query += " ORDER BY year DESC, clean_name ASC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        for r in rows:
            # Filter by recent (post-1996) if requested
            if recent_only and (r[4] is None or r[4] < 1996):
                continue
                
            source_badge = r[16] if has_source else "OMR"
            models.append({
                "model_name": r[0],
                "set_id": r[1],
                "parent_set_id": r[2],
                "clean_name": r[3],
                "year": r[4],
                "theme": r[5],
                "subtheme": r[6],
                "category_broad": r[7],
                "category_medium": r[8],
                "category_specific": r[9],
                "build_style": r[10],
                "custom_tags": r[11],
                "complexity_score": r[12],
                "is_downloaded": bool(r[13]),
                "omr_available": bool(r[14]),
                "omr_url": r[15],
                "source_badge": source_badge,
                "source_engine": source_badge,
                "coordinate_matrix": r[17] if has_source else "IDENTITY"
            })
    else:
        # Fallback to Build_Steps if taxonomy seeder hasn't run yet
        cursor.execute("PRAGMA table_info(Build_Steps)")
        cols = [row[1] for row in cursor.fetchall()]
        has_source = "source_engine" in cols
        
        query = "SELECT DISTINCT model_name"
        if has_source:
            query += ", source_engine"
        query += " FROM Build_Steps"
        
        params = []
        if source and has_source:
            sources_list = [s.strip().upper() for s in source.split(",") if s.strip()]
            if sources_list:
                placeholders = ",".join(["?"] * len(sources_list))
                query += f" WHERE source_engine IN ({placeholders})"
                params.extend(sources_list)
                
        query += " ORDER BY model_name ASC"
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        models = []
        for row in rows:
            source_badge = row[1] if has_source else "OMR"
            models.append({
                "model_name": row[0],
                "set_id": None,
                "parent_set_id": None,
                "clean_name": row[0],
                "year": None,
                "theme": None,
                "subtheme": None,
                "category_broad": "Other",
                "category_medium": "Other",
                "category_specific": "Other",
                "build_style": "System",
                "custom_tags": "",
                "complexity_score": 0.0,
                "is_downloaded": True,
                "omr_available": False,
                "omr_url": None,
                "source_badge": source_badge,
                "source_engine": source_badge,
                "coordinate_matrix": "IDENTITY"
            })
        
    conn.close()
    return {"models": models}

@app.post("/api/models/{model_name}/download")
async def download_and_ingest_model(model_name: str, background_tasks: BackgroundTasks):
    """
    Downloads the model from OMR, standardizes it, runs batch_ingest_datasets,
    and returns when done.
    """
    import urllib.request
    import hashlib
    
    if not os.path.exists(db_path):
        raise HTTPException(status_code=404, detail="Database not initialized.")
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 1. Look up the set metadata in Model_Taxonomy
    cursor.execute("""
        SELECT set_id, clean_name, year, theme, subtheme, omr_available, omr_url 
        FROM Model_Taxonomy 
        WHERE model_name = ?
    """, (model_name,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Model not found in taxonomy catalog.")
        
    set_id, clean_name, year, theme, subtheme, omr_avail, omr_url = row
    if not omr_avail or not omr_url:
        conn.close()
        raise HTTPException(status_code=400, detail="This model is not available in the OMR repository.")
        
    # Check if already downloaded/ingested
    cursor.execute("SELECT filepath FROM Ingestion_Manifest WHERE model_name = ?", (model_name,))
    manifest_row = cursor.fetchone()
    if manifest_row and os.path.exists(manifest_row[0]):
        conn.close()
        return {"status": "success", "message": "Model already downloaded and ingested.", "model_name": model_name}
        
    # 2. Download from OMR
    print(f"[*] Downloading {model_name} from {omr_url}...")
    try:
        req = urllib.request.Request(
            omr_url, 
            headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=15) as response:
            data = response.read()
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Failed to download model from OMR: {e}")
        
    # 3. Save to datasets/omr_raw first, then standardize and save to datasets/omr_models
    raw_filename = omr_url.split('/')[-1]
    raw_dest = os.path.join(root_dir, "datasets", "omr_raw", raw_filename)
    os.makedirs(os.path.dirname(raw_dest), exist_ok=True)
    with open(raw_dest, "wb") as f:
        f.write(data)
        
    # Standardize filename
    ext = os.path.splitext(raw_filename)[1]
    standardized_filename = model_name if model_name.endswith(ext) else f"{model_name}{ext}"
    model_dest = os.path.join(root_dir, "datasets", "omr_models", standardized_filename)
    os.makedirs(os.path.dirname(model_dest), exist_ok=True)
    with open(model_dest, "wb") as f:
        f.write(data)
        
    # Calculate hash
    sha256 = hashlib.sha256()
    sha256.update(data)
    file_hash = sha256.hexdigest()
    
    # 4. Ingest the single file to populate the database
    from scripts.batch_ingest_ldr import batch_ingest_datasets
    try:
        # Ingest only this single file!
        batch_ingest_datasets(
            target_dirs=[model_dest],
            db_path=db_path,
            purge=False
        )
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=f"Failed to ingest LDraw model: {e}")
        
    # 5. Insert manifest and update Model_Taxonomy
    cursor.execute("INSERT OR REPLACE INTO Ingestion_Manifest (model_name, filepath, sha256_hash) VALUES (?, ?, ?)",
                   (standardized_filename, model_dest, file_hash))
                   
    # Classify semantics
    cursor.execute("SELECT COUNT(*), SUM(CASE WHEN is_snot=1 THEN 1 ELSE 0 END) FROM Build_Steps WHERE model_name = ?", (standardized_filename,))
    stats_row = cursor.fetchone()
    part_count = stats_row[0] or 0
    snot_count = stats_row[1] or 0
    
    # Calculate semantics using mass_omr_ingestion functions
    try:
        from scripts.mass_omr_ingestion import classify_model_semantics
        broad, medium, specific, style, tags, complexity = classify_model_semantics(
            standardized_filename, clean_name, theme, subtheme, part_count, snot_count, year
        )
    except Exception:
        broad, medium, specific, style, tags, complexity = "Other", "Other", "Other", "System", "", 0.0
    
    cursor.execute("""
        UPDATE Model_Taxonomy 
        SET is_downloaded = 1, category_broad = ?, category_medium = ?, category_specific = ?, 
            build_style = ?, custom_tags = ?, complexity_score = ?
        WHERE set_id = ?
    """, (broad, medium, specific, style, tags, complexity, set_id))
    
    conn.commit()
    conn.close()
    
    return {
        "status": "success", 
        "message": f"Successfully downloaded and ingested model {standardized_filename}.",
        "model_name": standardized_filename
    }

try:
    from src.backend.generative_assembly.ldraw_color_registry import COLOR_REGISTRY
except ImportError:
    from backend.generative_assembly.ldraw_color_registry import COLOR_REGISTRY

PART_DESC_CACHE = {}

def get_part_description(part_id: str) -> str:
    """
    Retrieves the official human-readable part description from the first line of the .dat CAD file.
    """
    clean_id = part_id.replace(".dat", "").replace(".DAT", "")
    if clean_id in PART_DESC_CACHE:
        return PART_DESC_CACHE[clean_id]
    
    file_path = resolve_ldraw_path(f"{clean_id}.dat")
    desc = f"Part {clean_id}"
    if file_path and os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                first_line = f.readline().strip()
                if first_line.startswith("0 "):
                    desc = first_line[2:].strip()
        except Exception:
            pass
    PART_DESC_CACHE[clean_id] = desc
    return desc

@app.get("/api/models/{model_name}/bom")
async def get_model_bom(model_name: str):
    """
    Returns the Bill of Materials (BOM) inventory manifest for a given model,
    grouped by part_id, color, transparency, and SNOT status.
    """
    ldr_path = None
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT filepath FROM Ingestion_Manifest WHERE model_name = ?", (model_name,))
            row = cursor.fetchone()
            conn.close()
            if row and os.path.exists(row[0]):
                ldr_path = row[0]
        except Exception:
            pass
            
    if not ldr_path:
        ldr_path = resolve_ldraw_path(model_name)
        
    bom_dict = {}

    if ldr_path and os.path.exists(ldr_path):
        parsed_instances = generate_instanced_matrices(ldr_path)
        for inst in parsed_instances:
            pid = inst["part_id"]
            c_code = inst.get("color_code", 16)
            c_name = inst.get("color_name", "Default")
            hex_color = inst.get("hex_color", "#E0E0E0")
            is_trans = inst.get("is_transparent", False)
            is_snot = inst.get("is_snot", False)

            key = (pid, c_code, is_snot)
            if key not in bom_dict:
                bom_dict[key] = {
                    "part_id": pid,
                    "part_name": get_part_description(pid),
                    "color_code": c_code,
                    "color_name": c_name,
                    "hex_color": hex_color,
                    "is_transparent": is_trans,
                    "is_snot": is_snot,
                    "count": 0
                }
            bom_dict[key]["count"] += 1
    else:
        if not os.path.exists(db_path):
            raise HTTPException(status_code=404, detail="Database not initialized.")
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT b.part_id, b.color_code, b.is_snot, COUNT(*) as qty, p.name
            FROM Build_Steps b
            LEFT JOIN LDraw_Parts p ON b.part_id = p.part_id
            WHERE b.model_name = ?
            GROUP BY b.part_id, b.color_code, b.is_snot
            ORDER BY qty DESC
        """, (model_name,))
        rows = cursor.fetchall()
        conn.close()

        if not rows:
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found.")

        for r in rows:
            raw_pid = r[0]
            clean_pid = raw_pid.replace(".dat", "").replace(".DAT", "")
            c_code = r[1] if r[1] is not None else 16
            is_snot = bool(r[2])
            qty = r[3]
            p_name = r[4] or get_part_description(clean_pid)
            color_info = COLOR_REGISTRY.get_color(c_code)

            key = (clean_pid, c_code, is_snot)
            bom_dict[key] = {
                "part_id": clean_pid,
                "part_name": p_name,
                "color_code": color_info["code"],
                "color_name": color_info["name"],
                "hex_color": color_info["hex"],
                "is_transparent": color_info["is_transparent"],
                "is_snot": is_snot,
                "count": qty
            }

    bom_list = sorted(list(bom_dict.values()), key=lambda x: x["count"], reverse=True)
    total_bricks = sum(item["count"] for item in bom_list)
    total_snot = sum(item["count"] for item in bom_list if item["is_snot"])
    total_trans = sum(item["count"] for item in bom_list if item["is_transparent"])

    return {
        "model_name": model_name,
        "total_unique_parts": len(bom_list),
        "total_bricks": total_bricks,
        "total_snot": total_snot,
        "total_transparent": total_trans,
        "bom": bom_list
    }

def validate_matrix_payload(payload: dict):
    """
    Asserts that all matrices in the payload are serialized exclusively
    as 16-element lists/arrays of floats (column-major representation).
    """
    if "steps" in payload:
        for idx, step in enumerate(payload["steps"]):
            mat = step.get("matrix")
            if mat is not None:
                assert isinstance(mat, list), f"Matrix at step {idx} must be a list"
                assert len(mat) == 16, f"Matrix at step {idx} must have exactly 16 elements, got {len(mat)}"
                assert all(isinstance(x, (int, float)) for x in mat), f"Matrix at step {idx} must contain only numbers"
                
    if "instances" in payload:
        for grp_idx, group in enumerate(payload["instances"]):
            mats = group.get("matrices", [])
            for m_idx, mat in enumerate(mats):
                assert isinstance(mat, list), f"Matrix at group {grp_idx}, index {m_idx} must be a list"
                assert len(mat) == 16, f"Matrix at group {grp_idx}, index {m_idx} must have exactly 16 elements"
                assert all(isinstance(x, (int, float)) for x in mat), f"Matrix at group {grp_idx}, index {m_idx} must contain only numbers"
                
            insts = group.get("instances", [])
            for inst_idx, inst in enumerate(insts):
                mat = inst.get("matrix")
                if mat is not None:
                    assert isinstance(mat, list), f"Matrix at group {grp_idx}, instance {inst_idx} must be a list"
                    assert len(mat) == 16, f"Matrix at group {grp_idx}, instance {inst_idx} must have exactly 16 elements"
                    assert all(isinstance(x, (int, float)) for x in mat), f"Matrix at group {grp_idx}, instance {inst_idx} must contain only numbers"

@app.get("/api/models/{model_name}")
async def get_model_dag(model_name: str):
    """
    Returns all build steps, spatial coordinates, flat 16-element 4x4 column-major
    transformation matrices, realistic physical color metadata, and comprehensive
    diagnostics (resolved vs missing parts, hierarchy depth, unhandled token warnings).
    """
    ldr_path = None
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT filepath FROM Ingestion_Manifest WHERE model_name = ?", (model_name,))
            row = cursor.fetchone()
            conn.close()
            if row and os.path.exists(row[0]):
                ldr_path = row[0]
        except Exception:
            pass
            
    if not ldr_path:
        ldr_path = resolve_ldraw_path(model_name)
        
    if ldr_path and os.path.exists(ldr_path):
        dag_result = parse_model_dag(ldr_path)
        parsed_instances = dag_result["instances"]
        
        # Group by part_id AND transparency flag to allow distinct InstancedMesh materials
        grouped = {}
        for inst in parsed_instances:
            pid = inst["part_id"]
            is_trans = inst.get("is_transparent", False)
            is_snot = inst.get("is_snot", False)
            
            key = f"{pid}_{'trans' if is_trans else 'opaque'}"
            if key not in grouped:
                grouped[key] = {
                    "part_id": pid,
                    "is_transparent": is_trans,
                    "is_snot": is_snot,
                    "material_props": {
                        "is_transparent": is_trans,
                        "roughness": 0.1 if is_trans else 0.2,
                        "metalness": 0.0,
                        "transmission": 0.9 if is_trans else 0.0,
                        "opacity": 1.0 if is_trans else 1.0,
                        "ior": 1.58 if is_trans else 1.0,
                        "depthWrite": False if is_trans else True,
                        "clearcoat": 0.1 if not is_trans else 0.0
                    },
                    "instances": [],
                    "matrices": [],
                    "colors": []
                }
            
            inst_data = {
                "matrix": inst["matrix"],
                "hex_color": inst.get("hex_color", "#E0E0E0"),
                "color_int": inst.get("color_int", 0xE0E0E0),
                "color_code": inst.get("color_code", 16),
                "color_name": inst.get("color_name", "Default"),
                "is_snot": is_snot,
                "is_transparent": is_trans,
                "depth": inst.get("depth", 0)
            }
            grouped[key]["instances"].append(inst_data)
            grouped[key]["matrices"].append(inst["matrix"])
            grouped[key]["colors"].append(inst.get("hex_color", "#E0E0E0"))
            
        steps = []
        for idx, inst in enumerate(parsed_instances):
            steps.append({
                "step": idx + 1,
                "part_id": inst["part_id"],
                "is_snot": inst.get("is_snot", False),
                "color": inst.get("color", "16"),
                "hex_color": inst.get("hex_color", "#E0E0E0"),
                "color_name": inst.get("color_name", "Default"),
                "is_transparent": inst.get("is_transparent", False),
                "matrix": inst["matrix"],
                "depth": inst.get("depth", 0)
            })
            
        res = {
            "model_name": model_name,
            "total_parts": len(steps),
            "max_depth": dag_result["max_depth"],
            "resolved_count": dag_result["resolved_count"],
            "missing_count": dag_result["missing_count"],
            "missing_parts": dag_result["missing_parts"],
            "warnings": dag_result["warnings"],
            "steps": steps,
            "instances": list(grouped.values())
        }
        validate_matrix_payload(res)
        return res

    # Fallback to database query if model file is not directly found on disk
    if not os.path.exists(db_path):
        raise HTTPException(status_code=404, detail="Database not initialized.")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT b.step_sequence, b.part_id, b.color_code,
               b.matrix_t_x, b.matrix_t_y, b.matrix_t_z,
               b.matrix_r_00, b.matrix_r_01, b.matrix_r_02,
               b.matrix_r_10, b.matrix_r_11, b.matrix_r_12,
               b.matrix_r_20, b.matrix_r_21, b.matrix_r_22,
               b.is_snot,
               p.bbox_min_x, p.bbox_min_y, p.bbox_min_z, p.bbox_max_x, p.bbox_max_y, p.bbox_max_z
        FROM Build_Steps b
        LEFT JOIN LDraw_Parts p ON b.part_id = p.part_id
        WHERE b.model_name = ?
        ORDER BY b.step_sequence ASC
    """, (model_name,))
    
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found.")
        
    steps = []
    raw_instances_map = {}
    M_flip = np.diag([1.0, -1.0, -1.0])
    
    for r in rows:
        step_seq = r[0]
        raw_part_id = r[1]
        clean_part_id = raw_part_id.replace(".dat", "").replace(".DAT", "")
        color_code = r[2] if r[2] is not None else 16
        tx, ty, tz = float(r[3]), float(r[4]), float(r[5])
        
        # 3x3 LDraw Rotation Matrix
        r_00 = float(r[6]) if r[6] is not None else 1.0
        r_01 = float(r[7]) if r[7] is not None else 0.0
        r_02 = float(r[8]) if r[8] is not None else 0.0
        r_10 = float(r[9]) if r[9] is not None else 0.0
        r_11 = float(r[10]) if r[10] is not None else 1.0
        r_12 = float(r[11]) if r[11] is not None else 0.0
        r_20 = float(r[12]) if r[12] is not None else 0.0
        r_21 = float(r[13]) if r[13] is not None else 0.0
        r_22 = float(r[14]) if r[14] is not None else 1.0

        is_snot = bool(r[15])
        
        color_info = COLOR_REGISTRY.get_color(color_code)
        is_trans = color_info["is_transparent"]

        # Map LDraw transformation to WebGL
        R_ldr = np.array([[r_00, r_01, r_02], [r_10, r_11, r_12], [r_20, r_21, r_22]], dtype=np.float64)
        R_webgl = M_flip @ R_ldr @ M_flip
        T_webgl = np.array([0.004 * tx, -0.004 * ty, -0.004 * tz], dtype=np.float64)

        mat4 = np.eye(4, dtype=np.float64)
        mat4[:3, :3] = R_webgl
        mat4[:3, 3] = T_webgl

        flat_col_major = mat4.T.flatten().tolist()

        group_key = f"{clean_part_id}_{'trans' if is_trans else 'opaque'}"
        if group_key not in raw_instances_map:
            raw_instances_map[group_key] = {
                "part_id": clean_part_id,
                "is_transparent": is_trans,
                "is_snot": is_snot,
                "material_props": {
                    "is_transparent": is_trans,
                    "roughness": 0.1 if is_trans else 0.2,
                    "metalness": 0.0,
                    "transmission": 0.9 if is_trans else 0.0,
                    "opacity": 1.0 if is_trans else 1.0,
                    "ior": 1.58 if is_trans else 1.0,
                    "depthWrite": False if is_trans else True,
                    "clearcoat": 0.1 if not is_trans else 0.0
                },
                "instances": [],
                "matrices": [],
                "colors": []
            }
            
        inst_data = {
            "matrix": flat_col_major,
            "hex_color": color_info["hex"],
            "color_int": color_info["color_int"],
            "color_code": color_info["code"],
            "color_name": color_info["name"],
            "is_snot": is_snot,
            "is_transparent": is_trans
        }
        raw_instances_map[group_key]["instances"].append(inst_data)
        raw_instances_map[group_key]["matrices"].append(flat_col_major)
        raw_instances_map[group_key]["colors"].append(color_info["hex"])
        
        steps.append({
            "step": step_seq,
            "part_id": clean_part_id,
            "is_snot": is_snot,
            "color": str(color_code),
            "hex_color": color_info["hex"],
            "color_name": color_info["name"],
            "is_transparent": is_trans,
            "matrix": flat_col_major
        })
        
    res = {
        "model_name": model_name,
        "total_parts": len(steps),
        "steps": steps,
        "instances": list(raw_instances_map.values())
    }
    validate_matrix_payload(res)
    return res

@app.get("/api/models/{model_name}/taxonomy")
async def get_model_taxonomy(model_name: str):
    """
    Returns the semantic taxonomy and complexity index details for a given model.
    """
    if not os.path.exists(db_path):
        raise HTTPException(status_code=404, detail="Database not initialized.")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT set_id, clean_name, year, theme, subtheme, category_broad, category_medium, category_specific, build_style, custom_tags, complexity_score
        FROM Model_Taxonomy
        WHERE model_name = ?
    """, (model_name,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail=f"Taxonomy metadata not found for model '{model_name}'.")
        
    return {
        "model_name": model_name,
        "set_id": row[0],
        "clean_name": row[1],
        "year": row[2],
        "theme": row[3],
        "subtheme": row[4],
        "classification": {
            "broad": row[5],
            "medium": row[6],
            "specific": row[7]
        },
        "build_style": row[8],
        "custom_tags": [t.strip() for t in row[9].split(",")] if row[9] else [],
        "complexity_score": row[10]
    }

# Global state for Mass Ingestion progress tracking
ingestion_state = {
    "status": "idle",
    "current_model": "",
    "processed_count": 0,
    "total_count": 0,
    "progress_pct": 0.0,
    "error_message": ""
}

def bg_ingest_task(directory_path: str):
    global ingestion_state
    ingestion_state["status"] = "running"
    ingestion_state["current_model"] = "Scanning directory..."
    ingestion_state["processed_count"] = 0
    ingestion_state["total_count"] = 0
    ingestion_state["progress_pct"] = 0.0
    ingestion_state["error_message"] = ""

    try:
        from scripts.batch_ingest_ldr import batch_ingest_datasets
        
        def progress_callback(model_name, current_idx, total_count, state_str):
            global ingestion_state
            ingestion_state["current_model"] = model_name
            ingestion_state["processed_count"] = current_idx + 1
            ingestion_state["total_count"] = total_count
            ingestion_state["progress_pct"] = round((current_idx + 1) / total_count * 100, 2)
            
        batch_ingest_datasets(
            target_dirs=[directory_path],
            db_path="brickgenius_graph.db",
            purge=True,
            progress_callback=progress_callback
        )
        
        ingestion_state["status"] = "completed"
        ingestion_state["current_model"] = ""
        ingestion_state["progress_pct"] = 100.0
    except Exception as e:
        ingestion_state["status"] = "error"
        ingestion_state["error_message"] = str(e)
        import traceback
        traceback.print_exc()

@app.post("/api/ingest")
async def start_ingestion(background_tasks: BackgroundTasks, directory_path: str = None):
    global ingestion_state
    if ingestion_state["status"] == "running":
        return {"message": "Ingestion is already running.", "status": ingestion_state}
        
    if not directory_path:
        directory_path = os.path.join(root_dir, "datasets", "omr_models")
        
    if not os.path.exists(directory_path):
        raise HTTPException(status_code=400, detail=f"Directory '{directory_path}' does not exist.")
        
    background_tasks.add_task(bg_ingest_task, directory_path)
    return {"message": "Ingestion started in background.", "status": ingestion_state}

@app.get("/api/ingest/status")
async def get_ingestion_status():
    global ingestion_state
    return ingestion_state

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
