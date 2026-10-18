# scripts/mass_omr_ingestion.py
import os
import sys
import sqlite3
import hashlib
import shutil
import subprocess
import urllib.request
import gzip
import csv
import io
import re
import math

# Setup paths
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

DB_PATH = os.path.join(ROOT_DIR, "brickgenius_graph.db")
OMR_RAW_DIR = os.path.join(ROOT_DIR, "datasets", "omr_raw")
OMR_MODELS_DIR = os.path.join(ROOT_DIR, "datasets", "omr_models")

def calculate_sha256(filepath):
    sha256 = hashlib.sha256()
    try:
        with open(filepath, 'rb') as f:
            while chunk := f.read(8192):
                sha256.update(chunk)
        return sha256.hexdigest()
    except Exception as e:
        print(f"[!] Error hashing file {filepath}: {e}")
        return None

def clone_omr_repository():
    try:
        git_dir = os.path.join(OMR_RAW_DIR, ".git")
        if os.path.exists(git_dir):
            print("[*] OMR Git repository already exists. Pulling latest...", flush=True)
            result = subprocess.run(
                ["git", "-C", OMR_RAW_DIR, "pull", "--rebase", "--autostash"],
                check=True, timeout=120, capture_output=True, text=True
            )
            print(f"[+] OMR pull complete: {result.stdout.strip()}", flush=True)
        elif os.path.exists(OMR_RAW_DIR) and os.listdir(OMR_RAW_DIR):
            # Directory exists but is not a git repo — files already present locally, skip clone
            print("[*] datasets/omr_raw exists but is not a Git repo. Skipping clone, using local files.", flush=True)
        else:
            print("[*] Cloning LDraw OMR repository...", flush=True)
            os.makedirs(os.path.dirname(OMR_RAW_DIR), exist_ok=True)
            result = subprocess.run(
                ["git", "clone", "--depth", "1", "https://github.com/ldraw-org/omr.git", OMR_RAW_DIR],
                check=True, timeout=180, capture_output=True, text=True
            )
            print("[+] LDraw OMR cloned successfully.", flush=True)
    except Exception as e:
        print(f"[!] Warning: Git clone/pull failed ({e}). Fallback to local files will be triggered.", flush=True)

def stream_rebrickable_csv(url, table_name, columns, conn):
    print(f"[*] Downloading and streaming {table_name} from {url}...")
    try:
        req = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            compressed_data = response.read()
        
        with gzip.open(io.BytesIO(compressed_data), 'rt', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            cursor = conn.cursor()
            cursor.execute(f"DELETE FROM {table_name}")
            
            insert_query = f"INSERT OR REPLACE INTO {table_name} ({', '.join(columns)}) VALUES ({', '.join(['?']*len(columns))})"
            
            batch = []
            for row in reader:
                val = tuple(row.get(col) for col in columns)
                batch.append(val)
                if len(batch) >= 1000:
                    cursor.executemany(insert_query, batch)
                    batch = []
            if batch:
                cursor.executemany(insert_query, batch)
            conn.commit()
            print(f"[+] Loaded taxonomy records into {table_name}.")
    except Exception as e:
        print(f"[!] Warning: Failed to ingest Rebrickable taxonomy for {table_name}: {e}. Proceeding with fallback details...")

def pre_cache_metadata(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, parent_id FROM Rebrickable_Themes")
    themes = {}
    for tid, name, parent_id in cursor.fetchall():
        themes[tid] = {"name": name, "parent_id": parent_id}
        
    cursor.execute("SELECT set_num, name, year, theme_id FROM Rebrickable_Sets")
    sets = {}
    for set_num, name, year, theme_id in cursor.fetchall():
        sets[set_num] = {"name": name, "year": year, "theme_id": theme_id}
        
    return sets, themes

def lookup_set_metadata_cached(filename, sets_cache, themes_cache):
    """
    Extracts the core set ID from a filename and joins it against
    Rebrickable sets and themes tables to get official names, years, and theme hierarchy.
    """
    base_name = os.path.basename(filename)
    if base_name.startswith("#"):
        base_name = base_name[1:]
    m = re.match(r'^(\d{3,7})', base_name)
    if not m:
        return None
    set_id = m.group(1)
    
    # Try exact match, suffix match, or prefix match in memory
    match = None
    for k in [set_id, f"{set_id}-1"]:
        if k in sets_cache:
            match = (k, sets_cache[k])
            break
    if not match:
        for k, v in sets_cache.items():
            if k.startswith(f"{set_id}-"):
                match = (k, v)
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

def get_standardized_name(filename, meta):
    """
    Formats the name to the target output format:
    #<SetID> <Official Clean Name> (<Year>) ; <Theme> - <Subtheme>
    """
    if not meta:
        base_name = os.path.splitext(os.path.basename(filename))[0]
        m = re.match(r'^(\d{3,7})', base_name)
        if m:
            set_id = m.group(1)
            return f"#{set_id} {base_name}"
        return base_name
        
    set_id = meta["set_num"]
    clean_name = meta["name"]
    year = meta["year"]
    theme = meta["theme"]
    subtheme = meta["subtheme"]
    
    if theme and subtheme:
        formatted = f"#{set_id} {clean_name} ({year}) ; {theme} - {subtheme}"
    elif theme:
        formatted = f"#{set_id} {clean_name} ({year}) ; {theme}"
    else:
        formatted = f"#{set_id} {clean_name} ({year})"
        
    # Sanitize characters that are forbidden in filenames on Windows
    for char in ['<', '>', ':', '"', '/', '\\', '|', '?', '*']:
        formatted = formatted.replace(char, '')
    return formatted

def classify_model_semantics(model_name, clean_name, theme, subtheme, part_count, snot_count, year):
    broad = "Other"
    medium = "Other"
    specific = "Other"
    style = "System"
    tags = []
    
    text = f"{model_name} {clean_name} {theme} {subtheme}".lower()
    
    # 1. Broad / Medium / Specific classification
    if any(x in text for x in ["car", "truck", "vehicle", "auto", "racer", "ferrari", "rover", "buggy", "jeep"]):
        broad = "Machine"
        medium = "Land Vehicle"
        specific = "Car"
        if "truck" in text:
            specific = "Truck"
    elif any(x in text for x in ["train", "locomotive", "rail", "tram", "caboose", "flatcar", "station"]):
        broad = "Machine"
        medium = "Land Vehicle"
        specific = "Train"
    elif any(x in text for x in ["plane", "aircraft", "helicopter", "flight", "flyer", "aviation", "propeller"]):
        broad = "Machine"
        medium = "Aircraft"
        specific = "Airplane"
        if "helicopter" in text:
            specific = "Helicopter"
    elif any(x in text for x in ["starfighter", "shuttle", "spacecraft", "apollo", "lander", "satellite", "falcon", "destroyer", "cruiser", "x-wing", "fighter"]):
        broad = "Machine"
        medium = "Spacecraft"
        specific = "Starfighter"
        if "shuttle" in text:
            specific = "Space Shuttle"
    elif any(x in text for x in ["castle", "fortress", "house", "building", "shop", "bank", "station", "office", "restaurant", "cafe", "bridge", "tower", "modular", "home"]):
        broad = "Structure"
        medium = "Building"
        specific = "House"
        if "castle" in text:
            specific = "Castle"
        elif "bridge" in text:
            specific = "Bridge"
        elif "tower" in text:
            specific = "Tower"
    elif any(x in text for x in ["figure", "statue", "bust", "sculpture", "brickheadz", "headz", "character", "creature", "animal", "dragon", "yoda", "grievous"]):
        broad = "Creature"
        medium = "Figure"
        specific = "Character"
        if any(x in text for x in ["dragon", "dinosaur", "animal", "cat", "dog", "bear"]):
            specific = "Creature"
            
    # 2. Build Style
    if "brickheadz" in text or "headz" in text:
        style = "BrickHeadz"
        broad = "Creature"
        medium = "Figure"
        specific = "Character"
    elif "ucs" in text or "ultimate collector" in text or "collector's" in text:
        style = "UCS"
    elif "microscale" in text or "mini modular" in text or "micro" in text:
        style = "Microscale"
    elif "technic" in text or "mindstorms" in text:
        style = "Technic"
    elif "mosaic" in text or "art" in text:
        style = "Mosaic"
    elif any(x in text for x in ["minifig", "town", "city", "modular"]):
        style = "Minifig-scale"
        
    # 3. Custom tags
    snot_ratio = snot_count / part_count if part_count > 0 else 0
    if snot_ratio > 0.3:
        tags.append("snot_heavy")
    elif snot_ratio > 0.1:
        tags.append("snot_moderate")
        
    if "modular" in text:
        tags.append("modular_street")
    if "display" in text or "stand" in text or style == "UCS":
        tags.append("display_stand")
    if broad == "Structure":
        tags.append("architectural")
    if broad == "Creature":
        tags.append("character_sculpture")
        
    # 4. Complexity score calculation (weighted by SNOT ratio, part count, and modern era bonus)
    complexity_score = math.log10(max(part_count, 1)) * 5.0
    complexity_score += snot_ratio * 10.0
    if year and year >= 1996:
        # Age bonus (up to 5.0 score for modern post-1996 sets)
        age_bonus = min(5.0, (year - 1996) / 6.0)
        complexity_score += age_bonus
        
    return broad, medium, specific, style, ",".join(tags), round(complexity_score, 2)

def sync_taxonomy_and_rebrickable_sets(conn, sets_cache, themes_cache):
    print("[*] Rebuilding Model_Taxonomy with Rebrickable index and alternate builds...", flush=True)
    cursor = conn.cursor()
    
    # 1. Create Model_Taxonomy with updated schema
    cursor.execute("DROP TABLE IF EXISTS Model_Taxonomy")
    cursor.execute("""
    CREATE TABLE Model_Taxonomy (
        model_name TEXT PRIMARY KEY,
        set_id TEXT,
        parent_set_id TEXT,
        clean_name TEXT,
        year INTEGER,
        theme TEXT,
        subtheme TEXT,
        category_broad TEXT,
        category_medium TEXT,
        category_specific TEXT,
        build_style TEXT,
        custom_tags TEXT,
        complexity_score REAL,
        is_downloaded INTEGER DEFAULT 0,
        omr_available INTEGER DEFAULT 0,
        omr_url TEXT
    )
    """)
    
    # 2. Get list of files in datasets/omr_raw to check OMR availability
    raw_files = {}
    if os.path.exists(OMR_RAW_DIR):
        for f in os.listdir(OMR_RAW_DIR):
            if f.lower().endswith(('.mpd', '.ldr')):
                m = re.match(r'^(\d{3,7})', f)
                if m:
                    raw_files[m.group(1)] = f
                    
    # 3. Load all currently ingested models from Ingestion_Manifest
    cursor.execute("SELECT model_name, filepath, sha256_hash FROM Ingestion_Manifest")
    ingested_models = {}
    for name, path, fhash in cursor.fetchall():
        # Get set ID
        m = re.match(r'^#?(\d{3,7})', name)
        set_id = m.group(1) if m else None
        
        # Check if alternate build
        is_alt = False
        parent_id = None
        if set_id:
            name_lower = name.lower()
            if any(x in name_lower for x in ["b-model", "c-model", "_b", "_c", "alternative", "balance", "tractor"]):
                is_alt = True
                parent_id = set_id
                
        # Query ingested part counts and compile taxonomy classifications
        cursor.execute("SELECT COUNT(*), SUM(CASE WHEN is_snot=1 THEN 1 ELSE 0 END) FROM Build_Steps WHERE model_name = ?", (name,))
        stats_row = cursor.fetchone()
        part_count = stats_row[0] or 0
        snot_count = stats_row[1] or 0
        
        meta = lookup_set_metadata_cached(name, sets_cache, themes_cache)
        clean_name = meta["name"] if meta else os.path.splitext(name)[0]
        year = meta["year"] if meta else None
        theme = meta["theme"] if meta else None
        subtheme = meta["subtheme"] if meta else None
        
        broad, medium, specific, style, tags, complexity = classify_model_semantics(
            name, clean_name, theme, subtheme, part_count, snot_count, year
        )
        
        ingested_models[name] = {
            "set_id": set_id,
            "parent_set_id": parent_id if is_alt else None,
            "clean_name": clean_name,
            "year": year,
            "theme": theme,
            "subtheme": subtheme,
            "category_broad": broad,
            "category_medium": medium,
            "category_specific": specific,
            "build_style": style,
            "custom_tags": tags,
            "complexity_score": complexity,
            "is_downloaded": 1
        }
        
    # Write ingested models to Model_Taxonomy
    for name, data in ingested_models.items():
        set_num = data["set_id"]
        omr_avail = 1 if set_num in raw_files else 0
        omr_url = f"https://library.ldraw.org/library/omr/{raw_files[set_num]}" if omr_avail else None
        
        cursor.execute("""
            INSERT OR REPLACE INTO Model_Taxonomy 
            (model_name, set_id, parent_set_id, clean_name, year, theme, subtheme, category_broad, category_medium, category_specific, build_style, custom_tags, complexity_score, is_downloaded, omr_available, omr_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, set_num, data["parent_set_id"], data["clean_name"], data["year"], data["theme"], data["subtheme"], 
              data["category_broad"], data["category_medium"], data["category_specific"], data["build_style"], data["custom_tags"], 
              data["complexity_score"], 1, omr_avail, omr_url))
        
    # 4. Now populate all other sets from Rebrickable sets cache
    inserted_sets = {data["set_id"] for data in ingested_models.values() if data["set_id"]}
    
    batch = []
    for set_num_raw, sdata in sets_cache.items():
        set_id = set_num_raw.split('-')[0]
        if set_id in inserted_sets:
            continue
            
        model_name = f"#{set_id} {sdata['name']} ({sdata['year']})"
        omr_avail = 1 if set_id in raw_files else 0
        omr_url = f"https://library.ldraw.org/library/omr/{raw_files[set_id]}" if omr_avail else None
        
        theme_name = ""
        subtheme_name = ""
        theme_id = sdata["theme_id"]
        if theme_id in themes_cache:
            theme_name = themes_cache[theme_id]["name"]
            parent_id = themes_cache[theme_id]["parent_id"]
            if parent_id in themes_cache:
                subtheme_name = theme_name
                theme_name = themes_cache[parent_id]["name"]
                
        broad, medium, specific = "Other", "Other", "Other"
        style = "System"
        tags = ""
        complexity = 0.0
        
        batch.append((model_name, set_id, None, sdata['name'], sdata['year'], theme_name, subtheme_name,
                      broad, medium, specific, style, tags, complexity, 0, omr_avail, omr_url))
                      
        if len(batch) >= 1000:
            cursor.executemany("""
                INSERT OR REPLACE INTO Model_Taxonomy 
                (model_name, set_id, parent_set_id, clean_name, year, theme, subtheme, category_broad, category_medium, category_specific, build_style, custom_tags, complexity_score, is_downloaded, omr_available, omr_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, batch)
            batch = []
            
    if batch:
        cursor.executemany("""
            INSERT OR REPLACE INTO Model_Taxonomy 
            (model_name, set_id, parent_set_id, clean_name, year, theme, subtheme, category_broad, category_medium, category_specific, build_style, custom_tags, complexity_score, is_downloaded, omr_available, omr_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, batch)
        
    conn.commit()
    print(f"[+] Ingested {len(sets_cache)} sets from Rebrickable cache into Model_Taxonomy database.", flush=True)

def main():
    conn = sqlite3.connect(DB_PATH, timeout=60)
    cursor = conn.cursor()

    # SQLite performance PRAGMAs
    cursor.execute('PRAGMA journal_mode=WAL;')
    cursor.execute('PRAGMA synchronous=NORMAL;')
    cursor.execute('PRAGMA busy_timeout=60000;')
    
    # Initialize manifest and taxonomy tables
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Ingestion_Manifest (
        model_name TEXT PRIMARY KEY,
        filepath TEXT,
        sha256_hash TEXT,
        ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    from scripts.batch_ingest_ldr import ensure_database_schema
    ensure_database_schema(cursor)
    conn.commit()
    
    def is_table_empty(cur, table_name):
        try:
            cur.execute(f"SELECT COUNT(*) FROM {table_name}")
            row = cur.fetchone()
            return row[0] == 0 if row else True
        except Exception:
            return True

    # 1. Fetch Rebrickable Taxonomy Daily CSV Dumps if they are empty
    if is_table_empty(cursor, "Rebrickable_Themes"):
        stream_rebrickable_csv(
            "https://rebrickable.com/media/downloads/themes.csv.gz",
            "Rebrickable_Themes",
            ["id", "name", "parent_id"],
            conn
        )
    if is_table_empty(cursor, "Rebrickable_Parts"):
        stream_rebrickable_csv(
            "https://rebrickable.com/media/downloads/parts.csv.gz",
            "Rebrickable_Parts",
            ["part_num", "name", "part_cat_id", "part_material"],
            conn
        )
    if is_table_empty(cursor, "Rebrickable_Categories"):
        stream_rebrickable_csv(
            "https://rebrickable.com/media/downloads/part_categories.csv.gz",
            "Rebrickable_Categories",
            ["id", "name"],
            conn
        )
    if is_table_empty(cursor, "Rebrickable_Sets"):
        stream_rebrickable_csv(
            "https://rebrickable.com/media/downloads/sets.csv.gz",
            "Rebrickable_Sets",
            ["set_num", "name", "year", "theme_id", "num_parts", "img_url"],
            conn
        )
    if is_table_empty(cursor, "Rebrickable_Inventories"):
        stream_rebrickable_csv(
            "https://rebrickable.com/media/downloads/inventories.csv.gz",
            "Rebrickable_Inventories",
            ["id", "version", "set_num"],
            conn
        )
    
    # Pre-cache metadata in RAM for O(1) matching during directory walk
    print("[*] Pre-caching Rebrickable taxonomy in RAM...")
    sets_cache, themes_cache = pre_cache_metadata(conn)
    print(f"[+] Loaded {len(sets_cache)} sets and {len(themes_cache)} themes into memory cache.")
    
    # 2. Clone Git OMR repo
    clone_omr_repository()
    
    # 3. Determine scan directory
    def has_model_files(directory):
        if not os.path.exists(directory):
            return False
        for root, _, files in os.walk(directory):
            for f in files:
                if f.lower().endswith(('.ldr', '.mpd')):
                    return True
        return False

    scan_dir = OMR_RAW_DIR
    if not has_model_files(OMR_RAW_DIR):
        print("[*] LDraw OMR raw directory contains no models. Falling back to scan existing models in OMR_MODELS_DIR...")
        scan_dir = OMR_MODELS_DIR
           
    print(f"[*] Scanning model files in: {scan_dir}...", flush=True)
    os.makedirs(OMR_MODELS_DIR, exist_ok=True)

    excluded_names = {"ldconfig.ldr", "ldcfgalt.ldr", "ldconfig_tlg.ldr"}
    new_files_to_ingest = []
    manifest_batch = []   # deferred manifest inserts — committed in bulk
    scanned = 0

    all_src_files = [
        (root, f)
        for root, _, files in os.walk(scan_dir)
        for f in files
        if (f.lower().endswith('.ldr') or f.lower().endswith('.mpd'))
        and f.lower() not in excluded_names
    ]
    total_src = len(all_src_files)
    print(f"[*] Found {total_src} model files to evaluate. Scanning...", flush=True)

    for root, f in all_src_files:
        scanned += 1
        if scanned % 100 == 0:
            print(f"  [scan] {scanned}/{total_src} files checked, {len(new_files_to_ingest)} queued for ingest...", flush=True)

        f_lower = f.lower()
        full_src_path = os.path.join(root, f)

        # --- Fast metadata lookup first (no I/O) ---
        meta = lookup_set_metadata_cached(f, sets_cache, themes_cache)
        standardized_name = get_standardized_name(f, meta)
        ext = os.path.splitext(f)[1]
        standardized_filename = f"{standardized_name}{ext}"
        target_dest_path = os.path.join(OMR_MODELS_DIR, standardized_filename)

        # --- Check if target already exists with same size+mtime (fast, no re-hash) ---
        if os.path.exists(target_dest_path):
            src_stat = os.stat(full_src_path)
            dst_stat = os.stat(target_dest_path)
            if src_stat.st_size == dst_stat.st_size:
                # File already copied and same size — register in manifest without re-hashing
                manifest_batch.append((standardized_filename, target_dest_path, "size_match"))
                if len(manifest_batch) >= 200:
                    cursor.executemany(
                        "INSERT OR REPLACE INTO Ingestion_Manifest (model_name, filepath, sha256_hash) VALUES (?, ?, ?)",
                        manifest_batch
                    )
                    conn.commit()
                    manifest_batch = []
                continue

        # --- Only SHA256 files that need it (new or size-changed) ---
        file_hash = calculate_sha256(full_src_path)
        if not file_hash:
            continue

        # Check Ingestion_Manifest by hash
        cursor.execute("SELECT model_name FROM Ingestion_Manifest WHERE sha256_hash = ?", (file_hash,))
        if cursor.fetchone():
            continue

        # New file — copy to omr_models
        try:
            shutil.copy2(full_src_path, target_dest_path)
        except Exception as e:
            print(f"[!] Error copying {full_src_path} to {target_dest_path}: {e}", flush=True)
            continue

        new_files_to_ingest.append((standardized_filename, target_dest_path, file_hash))

    # Flush remaining manifest batch
    if manifest_batch:
        cursor.executemany(
            "INSERT OR REPLACE INTO Ingestion_Manifest (model_name, filepath, sha256_hash) VALUES (?, ?, ?)",
            manifest_batch
        )
        conn.commit()

    print(f"[+] Scan complete. {len(new_files_to_ingest)} new unique model files to ingest.", flush=True)
    
    if new_files_to_ingest:
        from scripts.batch_ingest_ldr import batch_ingest_datasets
        
        # Ingest only the directory OMR_MODELS_DIR
        batch_ingest_datasets(
            target_dirs=[OMR_MODELS_DIR],
            db_path="brickgenius_graph.db",
            purge=False
        )
        
        # After successful ingestion, commit manifest records
        for model_name, dest_path, file_hash in new_files_to_ingest:
            cursor.execute("INSERT OR REPLACE INTO Ingestion_Manifest (model_name, filepath, sha256_hash) VALUES (?, ?, ?)",
                           (model_name, dest_path, file_hash))
        conn.commit()
        print("[SUCCESS] All new model manifest entries committed successfully.", flush=True)
    else:
        print("[*] No new files to ingest.", flush=True)
        
    # Rebuild full taxonomy table with downloaded models + Rebrickable index
    sync_taxonomy_and_rebrickable_sets(conn, sets_cache, themes_cache)
    
    conn.close()

if __name__ == "__main__":
    main()
