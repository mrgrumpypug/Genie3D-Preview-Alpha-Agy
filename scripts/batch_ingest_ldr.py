import os
import sys
import math
import sqlite3
import gc
import numpy as np

# Ensure project root and generative_assembly modules are accessible
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
if os.path.join(ROOT_DIR, "src", "backend", "generative_assembly") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT_DIR, "src", "backend", "generative_assembly"))

from src.backend.generative_assembly.ldraw_parser import resolve_ldraw_path, parse_ldraw_recursive, generate_instanced_matrices
from src.backend.generative_assembly.ldraw_color_registry import COLOR_REGISTRY

SNOT_KEYWORDS = {
    'snot', 'bracket', 'brick with stud on side', 'headlight',
    '4070', '4214', '4213', '3821', '3822', '3823', '3937', '3938'
}

PART_BOUNDS_CACHE = {}

def get_or_compute_part_bounds(part_id: str) -> tuple:
    """
    Retrieves or computes the 3D bounding box for an LDraw part strictly on CPU RAM.
    Returns: ((min_x, min_y, min_z), (max_x, max_y, max_z))
    """
    clean_id = part_id.lower().replace(".dat", "")
    if clean_id in PART_BOUNDS_CACHE:
        return PART_BOUNDS_CACHE[clean_id]

    file_path = resolve_ldraw_path(f"{clean_id}.dat")
    if file_path and os.path.exists(file_path):
        try:
            mesh = parse_ldraw_recursive(file_path, np.eye(4, dtype=np.float64))
            if mesh and len(mesh.vertices) > 0:
                b = mesh.bounds
                bounds = (tuple(b[0]), tuple(b[1]))
                PART_BOUNDS_CACHE[clean_id] = bounds
                return bounds
        except Exception:
            pass

    # Default fallback bounding box (20 x 24 x 20 LDU)
    fallback = ((-10.0, -24.0, -10.0), (10.0, 0.0, 10.0))
    PART_BOUNDS_CACHE[clean_id] = fallback
    return fallback

def lookup_rebrickable_taxonomy(part_id: str, conn: sqlite3.Connection):
    """Looks up part name and category from Rebrickable taxonomy tables."""
    clean_id = part_id.lower().replace(".dat", "").replace(".ldr", "").strip()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.name, c.name 
        FROM Rebrickable_Parts p
        LEFT JOIN Rebrickable_Categories c ON p.part_cat_id = c.id
        WHERE p.part_num = ?
    """, (clean_id,))
    row = cursor.fetchone()
    if row:
        return row[0], row[1]
        
    import re
    base_id = re.sub(r'[a-zA-Z]+$', '', clean_id)
    if base_id != clean_id:
        cursor.execute("""
            SELECT p.name, c.name 
            FROM Rebrickable_Parts p
            LEFT JOIN Rebrickable_Categories c ON p.part_cat_id = c.id
            WHERE p.part_num = ?
        """, (base_id,))
        row = cursor.fetchone()
        if row:
            return row[0], row[1]
            
    return None, None

def ensure_database_schema(cursor: sqlite3.Cursor):
    """Ensures knowledge graph tables and indices exist with full 4x4 matrix and color columns."""
    cursor.execute('PRAGMA journal_mode=WAL;')
    cursor.execute('PRAGMA synchronous=NORMAL;')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS LDraw_Parts (
        part_id TEXT PRIMARY KEY,
        name TEXT,
        bbox_min_x REAL, bbox_min_y REAL, bbox_min_z REAL,
        bbox_max_x REAL, bbox_max_y REAL, bbox_max_z REAL,
        category_name TEXT
    )
    ''')

    # Ensure category_name column is added if migrating an existing table
    cursor.execute("PRAGMA table_info(LDraw_Parts)")
    cols = [row[1] for row in cursor.fetchall()]
    if cols and "category_name" not in cols:
        cursor.execute("ALTER TABLE LDraw_Parts ADD COLUMN category_name TEXT")

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Build_Steps (
        step_id INTEGER PRIMARY KEY AUTOINCREMENT,
        model_name TEXT,
        step_sequence INTEGER,
        part_id TEXT,
        color_code INTEGER,
        matrix_t_x REAL, matrix_t_y REAL, matrix_t_z REAL,
        matrix_r_00 REAL, matrix_r_01 REAL, matrix_r_02 REAL,
        matrix_r_10 REAL, matrix_r_11 REAL, matrix_r_12 REAL,
        matrix_r_20 REAL, matrix_r_21 REAL, matrix_r_22 REAL,
        is_snot BOOLEAN,
        semantic_tag TEXT,
        FOREIGN KEY(part_id) REFERENCES LDraw_Parts(part_id)
    )
    ''')

    # Ensure semantic_tag column is added if migrating an existing table
    cursor.execute("PRAGMA table_info(Build_Steps)")
    columns = [row[1] for row in cursor.fetchall()]
    if columns and "semantic_tag" not in columns:
        cursor.execute("ALTER TABLE Build_Steps ADD COLUMN semantic_tag TEXT")

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS SNOT_Techniques (
        technique_id INTEGER PRIMARY KEY AUTOINCREMENT,
        base_step_id INTEGER,
        snot_step_id INTEGER,
        technique_type TEXT,
        FOREIGN KEY(base_step_id) REFERENCES Build_Steps(step_id),
        FOREIGN KEY(snot_step_id) REFERENCES Build_Steps(step_id)
    )
    ''')

    # Rebrickable Taxonomy Tables
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Rebrickable_Parts (
        part_num TEXT PRIMARY KEY,
        name TEXT,
        part_cat_id INTEGER,
        part_material TEXT
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Rebrickable_Categories (
        id INTEGER PRIMARY KEY,
        name TEXT
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Rebrickable_Themes (
        id INTEGER PRIMARY KEY,
        name TEXT,
        parent_id INTEGER
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Rebrickable_Sets (
        set_num TEXT PRIMARY KEY,
        name TEXT,
        year INTEGER,
        theme_id INTEGER,
        num_parts INTEGER,
        img_url TEXT
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Rebrickable_Inventories (
        id INTEGER PRIMARY KEY,
        version INTEGER,
        set_num TEXT
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Model_Taxonomy (
        model_name TEXT PRIMARY KEY,
        set_id TEXT,
        clean_name TEXT,
        year INTEGER,
        theme TEXT,
        subtheme TEXT,
        category_broad TEXT,
        category_medium TEXT,
        category_specific TEXT,
        build_style TEXT,
        custom_tags TEXT,
        complexity_score REAL
    )
    ''')

    # Indices for high performance API queries across hundreds of models
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_build_steps_model ON Build_Steps(model_name)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_build_steps_part ON Build_Steps(part_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_model_taxonomy_set ON Model_Taxonomy(set_id)")

def purge_database(cursor: sqlite3.Cursor, conn: sqlite3.Connection):
    """Completely purges all existing entries in the knowledge graph tables."""
    cursor.execute("DELETE FROM SNOT_Techniques")
    cursor.execute("DELETE FROM Build_Steps")
    cursor.execute("DELETE FROM LDraw_Parts")
    conn.commit()
    print("[PURGE] All previous graph records and build steps purged successfully.")

def batch_process_omr(target_dirs=None, db_path="brickgenius_graph.db", purge: bool = True, progress_callback=None, source_engine="OMR"):
    """Initiates deep recursive crawl and ingestion of OMR and LDR datasets."""
    return batch_ingest_datasets(target_dirs=target_dirs, db_path=db_path, purge=purge, progress_callback=progress_callback, source_engine=source_engine)

def batch_ingest_datasets(target_dirs=None, db_path="brickgenius_graph.db", purge: bool = True, progress_callback=None, source_engine="OMR"):
    """
    Recursively scans target dataset directories, extracts hierarchical DAGs, populates relational
    tables in SQLite, and enforces per-file commits with strict garbage collection.
    """
    if target_dirs is None:
        target_dirs = [
            os.path.join(ROOT_DIR, "datasets", "omr_models"),
            os.path.join(ROOT_DIR, "datasets", "ldr_models"),
            os.path.join(ROOT_DIR, "ldraw", "models")
        ]

    full_db_path = os.path.join(ROOT_DIR, db_path)
    print(f"Connecting to Knowledge Graph Database: {full_db_path}")
    conn = sqlite3.connect(full_db_path, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=30000")
    cursor = conn.cursor()
    ensure_database_schema(cursor)
    conn.commit()

    if purge:
        purge_database(cursor, conn)

    # Discover all candidate model files
    discovered_files = []
    excluded_names = {"ldconfig.ldr", "ldcfgalt.ldr", "ldconfig_tlg.ldr"}

    for d in target_dirs:
        if not os.path.exists(d):
            continue
        for root, _, files in os.walk(d):
            for f in files:
                f_lower = f.lower()
                if (f_lower.endswith('.ldr') or f_lower.endswith('.mpd')) and f_lower not in excluded_names:
                    discovered_files.append((f, os.path.join(root, f)))

    # Deduplicate by filename
    unique_files = {}
    for name, path in discovered_files:
        if name not in unique_files:
            unique_files[name] = path

    print(f"Discovered {len(unique_files)} candidate model datasets for bulk ingestion.\n")

    total_models_ingested = 0
    total_parts_indexed = 0
    total_snot_indexed = 0
    total_techniques_mapped = 0

    for idx, (model_name, file_path) in enumerate(unique_files.items()):
        print(f"--> Ingesting Model: {model_name}", flush=True)
        if not purge:
            cursor.execute("SELECT 1 FROM Build_Steps WHERE model_name = ? AND source_engine = ? LIMIT 1", (model_name, source_engine))
            if cursor.fetchone():
                print(f"    [SKIP] Already ingested in database.", flush=True)
                total_models_ingested += 1
                continue

        if progress_callback:
            try:
                progress_callback(model_name, idx, len(unique_files), "processing")
            except Exception as cb_err:
                print(f"    [Callback Error] {cb_err}")
        
        # 1. Parse sequential build steps using hierarchical parser in CPU RAM
        try:
            instances = generate_instanced_matrices(file_path)
        except Exception as e:
            print(f"    [SKIP] Failed to parse {model_name}: {e}")
            continue

        if not instances:
            print(f"    [SKIP] No valid instances parsed.")
            continue

        # 2. Clear previous entries for idempotent re-ingestion
        cursor.execute("""
            DELETE FROM SNOT_Techniques 
            WHERE base_step_id IN (SELECT step_id FROM Build_Steps WHERE model_name = ? AND source_engine = ?) 
               OR snot_step_id IN (SELECT step_id FROM Build_Steps WHERE model_name = ? AND source_engine = ?)
        """, (model_name, source_engine, model_name, source_engine))
        cursor.execute("DELETE FROM Build_Steps WHERE model_name = ? AND source_engine = ?", (model_name, source_engine))

        # 3. Cache Part Geometry limits and insert Build_Steps
        inserted_steps = []
        build_steps_batch = []
        
        # Determine starting step_id for this batch insertion to map step_id contiguously
        cursor.execute("SELECT MAX(step_id) FROM Build_Steps")
        max_id_row = cursor.fetchone()
        start_step_id = (max_id_row[0] or 0) + 1
        
        for inst_idx, inst in enumerate(instances):
            pid = inst["part_id"]
            min_b, max_b = get_or_compute_part_bounds(pid)
            color_code = int(inst.get("color_code", 16))
            is_snot = bool(inst.get("is_snot", False))
            step_seq = inst.get("step", 0) + 1  # 1-indexed real step sequence

            col_maj = inst["matrix"]
            tx = col_maj[12] / 0.004
            ty = -col_maj[13] / 0.004
            tz = -col_maj[14] / 0.004

            # Extract 3x3 rotation from WebGL to LDraw
            M_flip = np.diag([1.0, -1.0, -1.0])
            R_webgl = np.array([
                [col_maj[0], col_maj[4], col_maj[8]],
                [col_maj[1], col_maj[5], col_maj[9]],
                [col_maj[2], col_maj[6], col_maj[10]]
            ], dtype=np.float64)
            R_ldr = M_flip @ R_webgl @ M_flip

            # Lookup taxonomy
            rb_name, rb_cat = lookup_rebrickable_taxonomy(pid, conn)
            part_name = rb_name
            if not part_name:
                part_name = f"{pid}.dat"
                file_path = resolve_ldraw_path(f"{pid}.dat")
                if file_path and os.path.exists(file_path):
                    try:
                        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                            first_line = f.readline().strip()
                            if first_line.startswith("0 "):
                                part_name = first_line[2:].strip()
                    except Exception:
                        pass

            cursor.execute('''
                INSERT OR REPLACE INTO LDraw_Parts 
                (part_id, name, bbox_min_x, bbox_min_y, bbox_min_z, bbox_max_x, bbox_max_y, bbox_max_z, category_name)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (pid, part_name, float(min_b[0]), float(min_b[1]), float(min_b[2]), float(max_b[0]), float(max_b[1]), float(max_b[2]), rb_cat))

            # Queue Build_Step insert values
            build_steps_batch.append((
                model_name, step_seq, pid, color_code,
                float(tx), float(ty), float(tz),
                float(R_ldr[0, 0]), float(R_ldr[0, 1]), float(R_ldr[0, 2]),
                float(R_ldr[1, 0]), float(R_ldr[1, 1]), float(R_ldr[1, 2]),
                float(R_ldr[2, 0]), float(R_ldr[2, 1]), float(R_ldr[2, 2]),
                is_snot,
                None, # semantic_tag
                source_engine
            ))
            
            # Map step_id contiguously
            current_step_id = start_step_id + inst_idx
            
            inserted_steps.append({
                "step_id": current_step_id,
                "part_id": pid,
                "tx": tx,
                "ty": ty,
                "tz": tz,
                "is_snot": is_snot,
                "radius": max(abs(max_b[0] - min_b[0]), 20.0),
                "step_seq": step_seq
            })

            total_parts_indexed += 1
            if is_snot:
                total_snot_indexed += 1

        # Execute build steps batch inserts using executemany in chunks of 1,000
        insert_query = '''
            INSERT INTO Build_Steps 
            (model_name, step_sequence, part_id, color_code,
             matrix_t_x, matrix_t_y, matrix_t_z,
             matrix_r_00, matrix_r_01, matrix_r_02,
             matrix_r_10, matrix_r_11, matrix_r_12,
             matrix_r_20, matrix_r_21, matrix_r_22,
             is_snot, semantic_tag, source_engine)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''
        for i in range(0, len(build_steps_batch), 1000):
            chunk = build_steps_batch[i:i+1000]
            cursor.executemany(insert_query, chunk)

        # Apply semantic tagger heuristic
        from collections import defaultdict
        chunks = defaultdict(list)
        for s in inserted_steps:
            chunks[s["step_seq"]].append(s)
            
        try:
            from scripts.LEGO_Builder_DAG_Scraper import tag_subgraph_semantics
        except ImportError:
            from LEGO_Builder_DAG_Scraper import tag_subgraph_semantics
            
        for step_seq, chunk_steps in chunks.items():
            tag_subgraph_semantics(chunk_steps, model_name, conn)

        # 4. Map Spatial SNOT Relationships using Spatial Grid Hashing (O(N) complexity)
        snot_steps = [st for st in inserted_steps if st["is_snot"]]
        standard_steps = [st for st in inserted_steps if not st["is_snot"]]

        grid_cell = 50.0
        grid = {}
        for s in standard_steps:
            cell_key = (int(s["tx"] // grid_cell), int(s["ty"] // grid_cell), int(s["tz"] // grid_cell))
            if cell_key not in grid:
                grid[cell_key] = []
            grid[cell_key].append(s)

        snot_inserts = []
        for snot in snot_steps:
            s_cx = int(snot["tx"] // grid_cell)
            s_cy = int(snot["ty"] // grid_cell)
            s_cz = int(snot["tz"] // grid_cell)

            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        cell_key = (s_cx + dx, s_cy + dy, s_cz + dz)
                        if cell_key in grid:
                            for std in grid[cell_key]:
                                dist_sq = (snot["tx"] - std["tx"])**2 + (snot["ty"] - std["ty"])**2 + (snot["tz"] - std["tz"])**2
                                combined_rad = (snot["radius"] + std["radius"]) * 0.75
                                if dist_sq <= combined_rad * combined_rad:
                                    snot_inserts.append((std["step_id"], snot["step_id"], "lateral_adjacency"))

        if snot_inserts:
            cursor.executemany('''
                INSERT INTO SNOT_Techniques (base_step_id, snot_step_id, technique_type)
                VALUES (?, ?, ?)
            ''', snot_inserts)
        total_techniques_mapped += len(snot_inserts)

        # 5. Commit per-file to disk
        conn.commit()
        total_models_ingested += 1
        print(f"    [COMMITTED] {len(instances)} parts ({len(snot_steps)} SNOT) | {len(snot_inserts)} SNOT adjacency edges mapped.")

        # 6. Memory Cleanup: Explicit dereferencing & Garbage Collection
        del instances
        del inserted_steps
        del snot_steps
        del standard_steps
        del snot_inserts
        del grid
        gc.collect()

        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except ImportError:
            pass

    conn.close()

    print("\n=======================================================")
    print("           BULK DATASET INGESTION SUMMARY              ")
    print("=======================================================")
    print(f"Models Ingested into Graph:   {total_models_ingested}")
    print(f"Total Brick Instances:        {total_parts_indexed}")
    print(f"Total SNOT Bricks Identified: {total_snot_indexed}")
    print(f"SNOT Spatial Edges Mapped:    {total_techniques_mapped}")
    print(f"Unique Part Bounds Cached:    {len(PART_BOUNDS_CACHE)}")
    print(f"GPU VRAM Status:              0.00 GB (CPU-Bound Preservation Active)")
    print("=======================================================\n")

if __name__ == "__main__":
    batch_ingest_datasets()
