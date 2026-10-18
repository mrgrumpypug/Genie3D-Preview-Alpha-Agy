# scripts/ingest_studio.py
import os
import re
import sys
import zipfile
import sqlite3

# Ensure project root and generative_assembly modules are accessible
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from scripts.batch_ingest_ldr import batch_ingest_datasets

DB_PATH = os.path.join(ROOT_DIR, "brickgenius_graph.db")
RAW_DIR = os.path.join(ROOT_DIR, "datasets", "studio_raw")
MODELS_DIR = os.path.join(ROOT_DIR, "datasets", "studio_models")

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)

# Common Studio to standard LDraw part ID mapping rules
STUDIO_PART_MAPPINGS = {
    # e.g., mapping custom BrickLink IDs to official LDraw IDs
    "3001_info": "3001",
    "3002_info": "3002",
    "3003_info": "3003",
    "3004_info": "3004",
    "3005_info": "3005",
}

def translate_studio_part_id(part_id: str) -> str:
    """Standardizes BrickLink-specific part IDs into official LDraw IDs."""
    clean_id = part_id.lower().strip()
    
    # 1. Direct dictionary mapping
    if clean_id in STUDIO_PART_MAPPINGS:
        return STUDIO_PART_MAPPINGS[clean_id]
        
    # 2. Strip standard Studio suffix tags
    clean_id = clean_id.replace("_info", "")
    clean_id = re.sub(r'^[bB][lL]_', '', clean_id) # Strip bl_ prefix if present
    
    # Ensure it ends with .dat or .ldr if it didn't have extension, but keep LDraw standard extension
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
    """Register Studio file in Model_Taxonomy database."""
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
        theme = "Studio"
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
        "Studio", 0.0, 1, 0, None,
        "STUDIO", "IDENTITY"
    ))
    conn.commit()
    conn.close()

def process_studio_io_file(io_file_path, sets_cache, themes_cache):
    """Extract model.ldr from .io zip container, clean part IDs, and write converted LDraw."""
    base_name = os.path.basename(io_file_path)
    print(f"[*] Processing Studio .io file: {io_file_path}...")
    
    try:
        with zipfile.ZipFile(io_file_path, 'r') as zip_ref:
            if 'model.ldr' not in zip_ref.namelist():
                print(f"[-] 'model.ldr' not found in Studio archive: {io_file_path}")
                return
                
            raw_content = zip_ref.read('model.ldr').decode('utf-8', errors='ignore')
            
        # Parse and translate LDraw content
        lines = raw_content.splitlines()
        translated_lines = []
        
        for line in lines:
            stripped = line.strip()
            # Type 1 line format: 1 <color> <x> <y> <z> <a> <b> <c> <d> <e> <f> <g> <h> <i> <part_id>
            if stripped.startswith('1 '):
                parts = stripped.split()
                if len(parts) >= 15:
                    part_id = parts[-1]
                    translated_part_id = translate_studio_part_id(part_id)
                    # Reconstruct line with standard LDraw part ID
                    new_line = " ".join(parts[:-1] + [translated_part_id])
                    translated_lines.append(new_line)
                else:
                    translated_lines.append(line)
            else:
                translated_lines.append(line)
                
        # Resolve standardized filename
        meta = lookup_metadata(base_name, sets_cache, themes_cache)
        std_name = get_standardized_filename(base_name, meta)
        dest_path = os.path.join(MODELS_DIR, std_name)
        
        # Write translated LDraw file
        with open(dest_path, 'w', encoding='utf-8') as f:
            f.write("\n".join(translated_lines))
            
        print(f"[+] Studio translation complete: {std_name}")
        register_in_taxonomy(std_name, meta)
        
    except Exception as e:
        print(f"[-] Failed to process Studio file {io_file_path}: {e}")

def run_studio_ingestion():
    sets_cache, themes_cache = load_rebrickable_cache()
    
    # Process all .io files in datasets/studio_raw
    io_files = [f for f in os.listdir(RAW_DIR) if f.lower().endswith('.io')]
    print(f"[*] Found {len(io_files)} Studio .io files to process.")
    
    for f in io_files:
        full_path = os.path.join(RAW_DIR, f)
        process_studio_io_file(full_path, sets_cache, themes_cache)
        
    # Trigger database ingestion
    if io_files:
        print("\n[*] Starting ingestion of Studio models into database...")
        batch_ingest_datasets(
            target_dirs=[MODELS_DIR],
            db_path="brickgenius_graph.db",
            purge=False, # Maintain OMR models in Build_Steps
            source_engine="STUDIO"
        )
    else:
        print("[*] No Studio files found to ingest.")

if __name__ == "__main__":
    run_studio_ingestion()
