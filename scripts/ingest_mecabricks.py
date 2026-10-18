# scripts/ingest_mecabricks.py
import os
import re
import sys
import json
import zipfile
import sqlite3
import numpy as np

# Ensure project root and generative_assembly modules are accessible
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from scripts.batch_ingest_ldr import batch_ingest_datasets

DB_PATH = os.path.join(ROOT_DIR, "brickgenius_graph.db")
RAW_DIR = os.path.join(ROOT_DIR, "datasets", "mecabricks_raw")
MODELS_DIR = os.path.join(ROOT_DIR, "datasets", "mecabricks_models")

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)

# Common Mecabricks to standard LDraw ID mappings
MECABRICKS_PART_MAPPINGS = {
    # e.g., mapping Mecabricks internal designators to standard LDraw parts
    "3001": "3001",
}

def translate_mecabricks_part_id(part_id: str) -> str:
    """Translates Mecabricks part designators to standard LDraw part IDs."""
    clean_id = part_id.lower().strip()
    if clean_id in MECABRICKS_PART_MAPPINGS:
        return MECABRICKS_PART_MAPPINGS[clean_id]
        
    # Strip any common non-numeric suffixes/prefixes Mecabricks might use
    clean_id = re.sub(r'^[a-zA-Z]+_', '', clean_id)
    if not clean_id.endswith(('.dat', '.ldr')):
        clean_id += ".dat"
    return clean_id

def load_rebrickable_cache():
    """Load sets cache from SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    sets = {}
    cursor.execute("SELECT set_num, name, year, theme_id FROM Rebrickable_Sets")
    for set_num, name, year, theme_id in cursor.fetchall():
        sets[set_num] = {"name": name, "year": year, "theme_id": theme_id}
        
    themes = {}
    cursor.execute("SELECT id, name, parent_id FROM Rebrickable_Themes")
    for tid, name, parent_id in cursor.fetchall():
        themes[tid] = {"name": name, "parent_id": parent_id}
        
    conn.close()
    return sets, themes

def lookup_metadata(filename, sets_cache, themes_cache):
    """Extract set number from filename and map against Rebrickable sets cache."""
    m = re.search(r'\b(\d{3,7})\b', filename)
    if not m:
        return None
    set_id = m.group(1)
    
    match = None
    for key in [set_id, f"{set_id}-1"]:
        if key in sets_cache:
            match = (key, sets_cache[key])
            break
            
    if match:
        set_num, sdata = match
        theme_id = sdata["theme_id"]
        theme_name = ""
        subtheme_name = ""
        
        if theme_id in themes_cache:
            theme_name = themes_cache[theme_id]["name"]
            parent_id = themes_cache[theme_id]["parent_id"]
            if parent_id in themes_cache:
                subtheme_name = theme_name
                theme_name = themes_cache[parent_id]["name"]
                
        return {
            "set_num": set_id,
            "name": sdata["name"],
            "year": sdata["year"],
            "theme": theme_name,
            "subtheme": subtheme_name
        }
    return None

def get_standardized_filename(filename, meta):
    """Formats file to canonical `#<set_num> <name> (<year>) ; <theme>.ldr`"""
    if not meta:
        m = re.search(r'\b(\d{3,7})\b', filename)
        if m:
            return f"#{m.group(1)} {os.path.splitext(filename)[0]}.ldr"
        return f"{os.path.splitext(filename)[0]}.ldr"
        
    set_id = meta["set_num"]
    name = meta["name"]
    year = meta["year"]
    theme = meta["theme"]
    subtheme = meta["subtheme"]
    
    if theme and subtheme:
        formatted = f"#{set_id} {name} ({year}) ; {theme} - {subtheme}"
    elif theme:
        formatted = f"#{set_id} {name} ({year}) ; {theme}"
    else:
        formatted = f"#{set_id} {name} ({year})"
        
    for char in ['<', '>', ':', '"', '/', '\\', '|', '?', '*']:
        formatted = formatted.replace(char, '')
    return f"{formatted}.ldr"

def register_in_taxonomy(model_name, meta):
    """Register Mecabricks file in Model_Taxonomy database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    if meta:
        set_id = meta["set_num"]
        clean_name = meta["name"]
        year = meta["year"]
        theme = meta["theme"]
        subtheme = meta["subtheme"]
    else:
        set_id = None
        clean_name = os.path.splitext(model_name)[0]
        year = None
        theme = "Mecabricks"
        subtheme = None
        
    cursor.execute("""
        INSERT OR REPLACE INTO Model_Taxonomy (
            model_name, set_id, parent_set_id, clean_name, year, theme, subtheme,
            category_broad, category_medium, category_specific, build_style,
            custom_tags, complexity_score, is_downloaded, omr_available, omr_url,
            source_engine, coordinate_matrix
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        model_name, set_id, None, clean_name, year, theme, subtheme,
        "Other", "Other", "Other", "System",
        "Mecabricks", 0.0, 1, 0, None,
        "MECABRICKS", "IDENTITY"
    ))
    conn.commit()
    conn.close()

def transform_matrix(mecabricks_mat, is_meters=True):
    """
    Transforms Mecabricks coordinate space (+Y UP, metric) to LDraw space (+Y DOWN, LDU).
    Scale conversion: 1 mm = 2.5 LDU (or 1 m = 2500.0 LDU).
    """
    scale_factor = 2500.0 if is_meters else 2.5
    
    # mecabricks_mat can be a 16-element flat list or a 4x4 matrix
    if len(mecabricks_mat) == 16:
        m = np.array(mecabricks_mat).reshape((4, 4))
    else:
        m = np.array(mecabricks_mat)
        
    # Extract translation and apply scale/flip
    tx = m[0, 3] * scale_factor
    ty = -m[1, 3] * scale_factor  # Flip Y (Y-up to Y-down)
    tz = -m[2, 3] * scale_factor  # Flip Z (Z-backwards to Z-forward)
    
    # Extract 3x3 rotation portion
    R_mecabricks = m[0:3, 0:3]
    
    # Apply standard coordinate flip: R_ldr = M_flip @ R_mecabricks @ M_flip
    M_flip = np.diag([1.0, -1.0, -1.0])
    R_ldr = M_flip @ R_mecabricks @ M_flip
    
    return tx, ty, tz, R_ldr

def process_zmbx_file(zmbx_path, sets_cache, themes_cache):
    """Parses zmbx container, converts mbx.json parts/matrices to LDraw file format."""
    base_name = os.path.basename(zmbx_path)
    print(f"[*] Processing Mecabricks .zmbx file: {zmbx_path}...")
    
    try:
        with zipfile.ZipFile(zmbx_path, 'r') as zip_ref:
            if 'mbx.json' not in zip_ref.namelist():
                print(f"[-] 'mbx.json' not found in Mecabricks archive: {zmbx_path}")
                return
            raw_content = zip_ref.read('mbx.json').decode('utf-8', errors='ignore')
            
        scene_data = json.loads(raw_content)
        
        # Determine if scene units are meters or millimeters
        # Check coordinates in the parts list
        max_coord = 0.0
        parts_list = scene_data.get("parts", [])
        for part in parts_list:
            mat = part.get("matrix", [])
            if len(mat) == 16:
                max_coord = max(max_coord, abs(mat[3]), abs(mat[7]), abs(mat[11]))
                
        is_meters = max_coord < 100.0  # Safe heuristic: mm coordinates are usually > 100
        print(f"[*] Unit heuristic: using {'meters' if is_meters else 'millimeters'} scaling.")
        
        # Build standard LDraw lines
        ldraw_lines = [
            "0 Mecabricks Translated Model",
            "0 Name: " + os.path.splitext(base_name)[0]
        ]
        
        for idx, part in enumerate(parts_list):
            part_id = part.get("part_id", "3001")
            color_code = part.get("color_code", 16) # Default 16 (LDraw Main Color)
            mat = part.get("matrix", np.eye(4).flatten().tolist())
            
            # Translate LDraw part ID
            clean_part_id = translate_mecabricks_part_id(part_id)
            
            # Apply space transformations
            tx, ty, tz, R_ldr = transform_matrix(mat, is_meters=is_meters)
            
            # LDraw type 1 format:
            # 1 <color> <tx> <ty> <tz> <a> <b> <c> <d> <e> <f> <g> <h> <i> <part_id>
            line = (
                f"1 {color_code} {tx:.4f} {ty:.4f} {tz:.4f} "
                f"{R_ldr[0,0]:.6f} {R_ldr[0,1]:.6f} {R_ldr[0,2]:.6f} "
                f"{R_ldr[1,0]:.6f} {R_ldr[1,1]:.6f} {R_ldr[1,2]:.6f} "
                f"{R_ldr[2,0]:.6f} {R_ldr[2,1]:.6f} {R_ldr[2,2]:.6f} "
                f"{clean_part_id}"
            )
            ldraw_lines.append(line)
            
        # Resolve standardized filename
        meta = lookup_metadata(base_name, sets_cache, themes_cache)
        std_name = get_standardized_filename(base_name, meta)
        dest_path = os.path.join(MODELS_DIR, std_name)
        
        # Save LDraw file
        with open(dest_path, 'w', encoding='utf-8') as f:
            f.write("\n".join(ldraw_lines))
            
        print(f"[+] Mecabricks ZMBX translation complete: {std_name}")
        register_in_taxonomy(std_name, meta)
        
    except Exception as e:
        print(f"[-] Failed to process Mecabricks file {zmbx_path}: {e}")

def run_mecabricks_ingestion():
    sets_cache, themes_cache = load_rebrickable_cache()
    
    # Process all .zmbx files in datasets/mecabricks_raw
    zmbx_files = [f for f in os.listdir(RAW_DIR) if f.lower().endswith('.zmbx')]
    print(f"[*] Found {len(zmbx_files)} Mecabricks .zmbx files to process.")
    
    for f in zmbx_files:
        full_path = os.path.join(RAW_DIR, f)
        process_zmbx_file(full_path, sets_cache, themes_cache)
        
    # Trigger database ingestion
    if zmbx_files:
        print("\n[*] Starting ingestion of Mecabricks models into database...")
        batch_ingest_datasets(
            target_dirs=[MODELS_DIR],
            db_path="brickgenius_graph.db",
            purge=False, # Maintain OMR models in Build_Steps
            source_engine="MECABRICKS"
        )
    else:
        print("[*] No Mecabricks files found to ingest.")

if __name__ == "__main__":
    run_mecabricks_ingestion()
