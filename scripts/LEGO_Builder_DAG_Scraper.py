import os
import numpy as np

try:
    from scripts.LDraw_Parser_and_Connectivity_Logic import parse_type_1_line
except ImportError:
    from LDraw_Parser_and_Connectivity_Logic import parse_type_1_line

def safe_read_ldraw(filepath):
    """Reads LDraw files, falling back to cp1252 if utf-8 fails."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            return f.readlines()
    except UnicodeDecodeError:
        with open(filepath, 'r', encoding='cp1252', errors='ignore') as f:
            return f.readlines()
    except Exception:
        with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
            return f.readlines()

class InstructionDAGScraper:
    def __init__(self, ldraw_dir: str = "ldraw"):
        self.ldraw_dir = ldraw_dir
        self.build_steps = []
        self.current_step = 0
        self.mpd_cache = {}

    def preload_mpd_to_cache(self, filepath: str):
        """Scans an MPD file and caches all internal sub-models into RAM."""
        self.mpd_cache.clear()
        if not os.path.isfile(filepath):
            return
        try:
            lines = safe_read_ldraw(filepath)
        except Exception:
            return
            
        current_file = None
        for line in lines:
            sline = line.strip()
            if sline.upper().startswith("0 FILE ") or sline.upper().startswith("0 FILE\t"):
                raw_name = sline[7:].strip().lower().replace('\\', '/')
                current_file = raw_name
                self.mpd_cache[current_file] = []
                base_name = os.path.basename(raw_name)
                self.mpd_cache[base_name] = self.mpd_cache[current_file]
                if not base_name.endswith('.ldr') and not base_name.endswith('.dat') and not base_name.endswith('.mpd'):
                    self.mpd_cache[base_name + '.ldr'] = self.mpd_cache[current_file]
            elif sline.upper().startswith("0 NOFILE"):
                current_file = None
            elif current_file is not None:
                self.mpd_cache[current_file].append(line)

    def resolve_ldraw_path(self, filename: str) -> str:
        if not filename:
            return None
        filename = filename.lower().replace('\\', '/')
        search_paths = [
            os.path.join(self.ldraw_dir, filename),
            os.path.join(self.ldraw_dir, "parts", filename),
            os.path.join(self.ldraw_dir, "p", filename),
            os.path.join("datasets", "omr_models", filename),
            os.path.join("datasets", "ldr_models", filename),
            os.path.join(self.ldraw_dir, "models", filename)
        ]
        for path in search_paths:
            if os.path.isfile(path):
                return path
        return None

    def record_brick_placement(self, sub_filename: str, world_matrix: np.ndarray, color_id: str = "16"):
        """Records a macroscopic brick placement into the parsed model DAG."""
        clean_id = os.path.basename(sub_filename).lower().replace('.dat', '')
        up_vector = world_matrix[0:3, 1]
        is_snot = not np.allclose(np.abs(up_vector), [0, 1, 0], atol=1e-2)
        
        self.build_steps.append({
            "step": self.current_step,
            "part_id": clean_id,
            "filename": sub_filename,
            "matrix": world_matrix,
            "color_id": color_id,
            "snot_flagged": is_snot
        })

    def parse_lines(self, lines: list, current_matrix: np.ndarray = None):
        """Recursively parses lines, halting at .dat boundary."""
        if current_matrix is None:
            current_matrix = np.eye(4, dtype=np.float32)

        for line in lines:
            parts = line.strip().split()
            if not parts:
                continue

            line_type = parts[0]
            if line_type == '0' and len(parts) > 1 and parts[1].upper() == 'STEP':
                self.current_step += 1
                continue

            if line_type == '1' and len(parts) >= 15:
                color_id, world_matrix, sub_file_name = parse_type_1_line(line, current_matrix)
                if not sub_file_name:
                    continue

                # 1. Normalize the sub-file string
                sub_file_name = " ".join(parts[14:]).strip().lower().replace('\\', '/')
                base_norm = os.path.basename(sub_file_name)

                # 2. Check the RAM cache for .mpd virtual sub-files FIRST
                is_virtual_subfile = (
                    sub_file_name in self.mpd_cache or 
                    base_norm in self.mpd_cache or
                    (sub_file_name + '.ldr') in self.mpd_cache or 
                    (base_norm + '.ldr') in self.mpd_cache or
                    (sub_file_name + '.mpd') in self.mpd_cache or
                    (base_norm + '.mpd') in self.mpd_cache
                )

                # 3. Resolve the actual disk path
                resolved_path = self.resolve_ldraw_path(sub_file_name) or self.resolve_ldraw_path(base_norm)

                # --- THE UNIVERSAL ARCHITECTURAL BOUNDARY ---
                is_terminal_part = False
                if resolved_path:
                    norm_path = resolved_path.replace('\\', '/')
                    if "/parts/" in norm_path or "/p/" in norm_path:
                        is_terminal_part = True

                if is_virtual_subfile or (resolved_path and not is_terminal_part):
                    cached = (
                        self.mpd_cache.get(sub_file_name) or 
                        self.mpd_cache.get(base_norm) or
                        self.mpd_cache.get(sub_file_name + '.ldr') or 
                        self.mpd_cache.get(base_norm + '.ldr') or
                        self.mpd_cache.get(sub_file_name + '.mpd') or
                        self.mpd_cache.get(base_norm + '.mpd')
                    )
                    if cached is not None:
                        self.parse_lines(cached, current_matrix=world_matrix)
                    elif resolved_path:
                        self.parse_file(resolved_path, current_matrix=world_matrix)
                else:
                    self.record_brick_placement(sub_file_name, world_matrix, color_id)

    def parse_file(self, file_path: str, current_matrix: np.ndarray = None):
        """Parses an LDraw/MPD file into sequential step-placement DAG."""
        if not os.path.exists(file_path):
            print(f"File not found: {file_path}")
            return None
        if current_matrix is None:
            current_matrix = np.eye(4, dtype=np.float32)

        if file_path.lower().endswith('.mpd'):
            self.preload_mpd_to_cache(file_path)
            root_key = "main.ldr"
            if root_key not in self.mpd_cache and self.mpd_cache:
                base_name = os.path.basename(file_path).lower()
                if base_name in self.mpd_cache:
                    root_key = base_name
                elif (base_name + '.ldr') in self.mpd_cache:
                    root_key = base_name + '.ldr'
                else:
                    root_key = next(iter(self.mpd_cache))
            if root_key in self.mpd_cache:
                self.parse_lines(self.mpd_cache[root_key], current_matrix=current_matrix)
                return self.build_steps

        lines = safe_read_ldraw(file_path)
        self.parse_lines(lines, current_matrix=current_matrix)
        return self.build_steps

    def parse_ldr_instructions(self, file_path: str):
        """
        Parses an .ldr or .mpd digital instruction file into a Step DAG.
        Identifies spatial rotation changes to detect SNOT techniques.
        Halts recursion at macroscopic physical .dat boundaries.
        """
        self.build_steps = []
        self.current_step = 0
        dag_nodes = self.parse_file(file_path)
        if dag_nodes:
            snot_count = sum(1 for node in dag_nodes if node.get("snot_flagged"))
            print(f"Scraped {len(dag_nodes)} parts across {self.current_step + 1} steps.")
            print(f"Identified {snot_count} potential sideways/SNOT connections.")
        return dag_nodes

SEMANTIC_ANCHORS = {
    "wheel_assembly": ["6014", "30391", "4185"], # Tire and rim part IDs
    "organic_appendage": ["3171", "67361", "15459"], # Animal/Mech joint SNOTs
    "canopy_cockpit": ["18973", "57783"] # Windscreens
}

def tag_subgraph_semantics(dag_chunk, model_name, conn):
    """
    Cross-reference parts in this specific build step against SEMANTIC_ANCHORS
    and update the SQLite Build_Steps table with a semantic_tag for the matching step.
    """
    import re
    detected_tag = None
    for part in dag_chunk:
        part_id = part.get("part_id", "").lower().replace(".dat", "").strip()
        base_id = re.sub(r'[a-zA-Z]+$', '', part_id)
        for tag, anchor_ids in SEMANTIC_ANCHORS.items():
            if base_id in anchor_ids or part_id in anchor_ids:
                detected_tag = tag
                break
        if detected_tag:
            break
            
    if detected_tag and conn:
        if "step_sequence" in dag_chunk[0]:
            step_seq = dag_chunk[0]["step_sequence"]
        else:
            step_seq = dag_chunk[0].get("step", 0) + 1
            
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE Build_Steps
            SET semantic_tag = ?
            WHERE model_name = ? AND step_sequence = ?
        """, (detected_tag, model_name, step_seq))
        conn.commit()
    return detected_tag

if __name__ == "__main__":
    scraper = InstructionDAGScraper()
    print("LEGO Builder DAG Scraper initialized in CPU RAM.")
