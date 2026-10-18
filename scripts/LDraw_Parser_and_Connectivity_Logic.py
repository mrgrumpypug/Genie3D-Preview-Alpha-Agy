import os
import numpy as np

def parse_type_1_line(line: str, parent_matrix: np.ndarray = None) -> tuple:
    """
    LDraw Type 1 Line structure:
    1 <color> x y z a b c d e f g h i <file>
    
    Constructs strictly native LDraw 4x4 Affine Matrix on CPU RAM and propagates
    parent matrix via np.dot(local_matrix, parent_matrix) (Local * Parent).
    Returns (color_id, world_matrix, sub_filename).
    """
    if parent_matrix is None:
        parent_matrix = np.eye(4, dtype=np.float32)
        
    parts = line.strip().split()
    if len(parts) < 15:
        # Return a 3-tuple to prevent unpacking errors downstream
        return None, parent_matrix, None 
        
    color_id = parts[1]
    
    # Extract translation
    tx, ty, tz = float(parts[2]), float(parts[3]), float(parts[4])
    
    # Extract 3x3 rotation/scaling matrix
    a, b, c = float(parts[5]), float(parts[6]), float(parts[7])
    d, e, f = float(parts[8]), float(parts[9]), float(parts[10])
    g, h, i = float(parts[11]), float(parts[12]), float(parts[13])
    
    # Construct native row-major LDraw 4x4 Affine Matrix
    local_matrix = np.array([
        [a, b, c, tx],
        [d, e, f, ty],
        [g, h, i, tz],
        [0, 0, 0, 1]
    ], dtype=np.float32)
    
    # Standard affine composition on CPU RAM: world_matrix = parent_matrix @ local_matrix
    world_matrix = np.dot(parent_matrix, local_matrix)
    
    # CRITICAL FIX: Reconstruct filename with spaces, lowercase it, and normalize slashes
    filename = " ".join(parts[14:]).strip().lower().replace('\\', '/')
    
    return color_id, world_matrix, filename

class LDrawParser:
    """
    Parses standard LDraw .dat and .mpd files to identify and extract connection points 
    (studs and anti-studs) by evaluating primitive sub-file structures and virtual RAM caches.
    """
    
    def __init__(self, ldraw_dir: str = "ldraw"):
        self.ldraw_dir = ldraw_dir
        self.part_cache = {}
        self.mpd_cache = {} # Holds virtual sub-files in RAM
        self.mpd_subfiles = self.mpd_cache # Alias for backwards compatibility
        
        # Standard LDraw primitives representing studs
        self.stud_primitives = {
            "stud.dat", "stud2.dat", "stud3.dat", "stud4.dat", 
            "studlogo.dat", "studp01.dat", "stud2a.dat"
        }
        
        # Standard LDraw primitives representing anti-studs (tubes, boxes, holes)
        self.antistud_primitives = {
            "tube.dat", "tube2.dat", "tube3.dat", 
            "box4.dat", "box5.dat", "hole.dat", "hole2.dat", 
            "hole3.dat", "hole4.dat"
        }

        # Standard LDraw stud and anti-stud sub-files
        self.connectivity_markers = {
            "stud.dat": "stud",
            "stud2.dat": "stud",
            "stud4.dat": "stud",
            "tube.dat": "anti-stud",
            "box5.dat": "anti-stud"
        }

    def preload_mpd_to_cache(self, filepath: str):
        """Scans an MPD file and caches all internal sub-models into RAM."""
        self.mpd_cache.clear()
        if not os.path.isfile(filepath):
            return
            
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
        except Exception:
            return
            
        current_file = None
        for line in lines:
            sline = line.strip()
            if sline.upper().startswith("0 FILE ") or sline.upper().startswith("0 FILE\t"):
                raw_name = sline[7:].strip().lower().replace('\\', '/')
                current_file = raw_name
                self.mpd_cache[current_file] = []
                # Store base name and extensions in cache
                base_name = os.path.basename(raw_name)
                self.mpd_cache[base_name] = self.mpd_cache[current_file]
                if not base_name.endswith('.ldr') and not base_name.endswith('.dat') and not base_name.endswith('.mpd'):
                    self.mpd_cache[base_name + '.ldr'] = self.mpd_cache[current_file]
            elif sline.upper().startswith("0 NOFILE"):
                current_file = None
            elif current_file is not None:
                self.mpd_cache[current_file].append(line)

    def index_mpd_file(self, filepath: str):
        """Alias for preload_mpd_to_cache."""
        self.preload_mpd_to_cache(filepath)

    def _build_transform_matrix(self, parts: list) -> np.ndarray:
        """
        Builds a 4x4 affine transformation matrix from LDraw line type 1 parameters.
        LDraw format: 1 <color> x y z a b c d e f g h i <file>
        """
        x, y, z = float(parts[2]), float(parts[3]), float(parts[4])
        a, b, c = float(parts[5]), float(parts[6]), float(parts[7])
        d, e, f = float(parts[8]), float(parts[9]), float(parts[10])
        g, h, i = float(parts[11]), float(parts[12]), float(parts[13])
        
        return np.array([
            [a, b, c, x],
            [d, e, f, y],
            [g, h, i, z],
            [0, 0, 0, 1]
        ], dtype=np.float64)

    def resolve_ldraw_path(self, filename: str) -> str:
        """Attempts to locate the sub-file within the standard LDraw directory structure."""
        return self._resolve_path(filename)

    def _resolve_path(self, filename: str) -> str:
        """
        Attempts to locate the sub-file within the standard LDraw directory structure.
        """
        if not filename:
            return None
        filename = filename.lower().replace('\\', '/')
        search_paths = [
            os.path.join(self.ldraw_dir, filename),
            os.path.join(self.ldraw_dir, "parts", filename),
            os.path.join(self.ldraw_dir, "p", filename),
            os.path.join(self.ldraw_dir, "parts", "s", filename),
            os.path.join(self.ldraw_dir, "p", "8", filename),
            os.path.join(self.ldraw_dir, "p", "48", filename),
            os.path.join("datasets", "omr_models", filename),
            os.path.join("datasets", "ldr_models", filename),
            os.path.join(self.ldraw_dir, "models", filename)
        ]
        
        for path in search_paths:
            if os.path.isfile(path):
                return path
        return None

    def find_connections(self, filepath: str, current_transform: np.ndarray = None, parsing_path: set = None) -> dict:
        """
        Recursively parses an LDraw file and its sub-files to locate studs and anti-studs.
        Returns a dictionary containing the 3D coordinates and orientation matrices.
        Supports Multi-Part Documents (.mpd) with virtual sub-file hierarchy in RAM.
        """
        if current_transform is None:
            current_transform = np.eye(4, dtype=np.float64)
            
        if parsing_path is None:
            parsing_path = set()

        connections = {
            "studs": [],
            "anti_studs": []
        }

        # Prevent cyclic reference recursion
        if not os.path.isfile(filepath) or filepath in parsing_path:
            return connections
            
        current_parsing_path = parsing_path | {filepath}

        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()

        # If opening an MPD, preload virtual sub-files into RAM cache
        if filepath.lower().endswith(".mpd"):
            self.preload_mpd_to_cache(filepath)
            root_key = "main.ldr"
            if root_key not in self.mpd_cache and self.mpd_cache:
                base_name = os.path.basename(filepath).lower()
                if base_name in self.mpd_cache:
                    root_key = base_name
                elif (base_name + '.ldr') in self.mpd_cache:
                    root_key = base_name + '.ldr'
                else:
                    root_key = next(iter(self.mpd_cache))
            if root_key in self.mpd_cache:
                return self._parse_connections_from_lines(self.mpd_cache[root_key], current_transform, current_parsing_path)

        return self._parse_connections_from_lines(lines, current_transform, current_parsing_path)

    def _parse_connections_from_lines(self, lines: list, current_transform: np.ndarray, current_parsing_path: set) -> dict:
        connections = {"studs": [], "anti_studs": []}
        for line in lines:
            line = line.strip()
            if not line or not line.startswith("1 "):
                continue
            
            color_id, world_matrix, sub_filename = parse_type_1_line(line, current_transform)
            if not sub_filename:
                continue
            
            base_filename = os.path.basename(sub_filename)
            
            is_stud = base_filename in self.stud_primitives or sub_filename in self.stud_primitives
            is_antistud = base_filename in self.antistud_primitives or sub_filename in self.antistud_primitives

            if is_stud or is_antistud:
                translation = world_matrix[:3, 3]
                orientation = world_matrix[:3, :3]
                
                conn_data = {
                    "primitive": base_filename,
                    "coordinates": translation,
                    "orientation": orientation
                }
                
                if is_stud:
                    connections["studs"].append(conn_data)
                else:
                    connections["anti_studs"].append(conn_data)
            elif (sub_filename in self.mpd_cache or 
                  base_filename in self.mpd_cache or 
                  (base_filename + '.ldr') in self.mpd_cache or 
                  (sub_filename + '.ldr') in self.mpd_cache or
                  (base_filename + '.mpd') in self.mpd_cache or
                  (sub_filename + '.mpd') in self.mpd_cache):
                # 1. Resolve in-memory virtual MPD sub-model from RAM cache FIRST
                cached_sub = (self.mpd_cache.get(sub_filename) or 
                              self.mpd_cache.get(base_filename) or 
                              self.mpd_cache.get(base_filename + '.ldr') or 
                              self.mpd_cache.get(sub_filename + '.ldr') or
                              self.mpd_cache.get(base_filename + '.mpd') or
                              self.mpd_cache.get(sub_filename + '.mpd'))
                sub_connections = self._parse_connections_from_lines(
                    cached_sub,
                    current_transform=world_matrix,
                    current_parsing_path=current_parsing_path
                )
                connections["studs"].extend(sub_connections["studs"])
                connections["anti_studs"].extend(sub_connections["anti_studs"])
            else:
                # 2. Fallback to OS disk check for standard primitives (e.g., 'parts/3001.dat')
                resolved_path = self.resolve_ldraw_path(sub_filename) or self.resolve_ldraw_path(base_filename)
                if resolved_path:
                    sub_connections = self.find_connections(
                        resolved_path, 
                        current_transform=world_matrix,
                        parsing_path=current_parsing_path
                    )
                    connections["studs"].extend(sub_connections["studs"])
                    connections["anti_studs"].extend(sub_connections["anti_studs"])

        return connections

    def parse_lines(self, lines: list, current_matrix: np.ndarray = None) -> dict:
        """Parses lines directly from memory cache."""
        if current_matrix is None:
            current_matrix = np.eye(4, dtype=np.float64)
        return self._parse_connections_from_lines(lines, current_matrix, set())

    def parse_file(self, filepath: str, current_matrix: np.ndarray = None) -> dict:
        """Parses an LDraw or MPD file, caching internal sub-models into RAM."""
        if current_matrix is None:
            current_matrix = np.eye(4, dtype=np.float64)
        if filepath.lower().endswith('.mpd'):
            self.preload_mpd_to_cache(filepath)
        return self.find_connections(filepath, current_transform=current_matrix)

    def record_brick_placement(self, part_id: str, world_matrix: np.ndarray, color_id: str = "16"):
        """Records a macroscopic brick placement into the parsed model DAG."""
        clean_id = os.path.basename(part_id).lower().replace('.dat', '')
        if not hasattr(self, 'build_steps'):
            self.build_steps = []
        self.build_steps.append({
            "part_id": clean_id,
            "filename": part_id,
            "matrix": world_matrix,
            "color_id": color_id
        })

    def parse_model_dag(self, filepath: str) -> list:
        """Parses an LDraw assembly file into macroscopic build steps, halting at .dat boundary."""
        self.build_steps = []
        if filepath.lower().endswith('.mpd'):
            self.preload_mpd_to_cache(filepath)
            root_key = "main.ldr"
            if root_key not in self.mpd_cache and self.mpd_cache:
                base_name = os.path.basename(filepath).lower()
                if base_name in self.mpd_cache:
                    root_key = base_name
                elif (base_name + '.ldr') in self.mpd_cache:
                    root_key = base_name + '.ldr'
                else:
                    root_key = next(iter(self.mpd_cache))
            if root_key in self.mpd_cache:
                self._parse_dag_from_lines(self.mpd_cache[root_key], np.eye(4, dtype=np.float32))
                return self.build_steps

        if os.path.isfile(filepath):
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
            self._parse_dag_from_lines(lines, np.eye(4, dtype=np.float32))
        return self.build_steps

    def _parse_dag_from_lines(self, lines: list, current_transform: np.ndarray = None):
        if current_transform is None:
            current_transform = np.eye(4, dtype=np.float32)
            
        for line in lines:
            line = line.strip()
            if not line or not line.startswith("1 "):
                continue
                
            parts = line.split()
            if len(parts) < 15:
                continue

            color_id, world_matrix, sub_file_name = parse_type_1_line(line, current_transform)
            if not sub_file_name:
                continue

            # 1. Normalize the sub-file string (fix the tokenization bug permanently)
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
            # If it is a primitive (p/) or a standard part (parts/), it is a TERMINAL NODE for the DAG.
            # We log the macro-part, but we DO NOT recurse into it to log its studs.
            is_terminal_part = False
            if resolved_path:
                norm_resolved = resolved_path.replace('\\', '/')
                if "/parts/" in norm_resolved or "/p/" in norm_resolved:
                    is_terminal_part = True

            if is_virtual_subfile or (resolved_path and not is_terminal_part):
                # It's an assembly or sub-model (.ldr, .mpd). RECURSE and map the children.
                # Apply row-major CPU matrix dot product: np.dot(local_matrix, parent_matrix)
                cached_sub = (
                    self.mpd_cache.get(sub_file_name) or 
                    self.mpd_cache.get(base_norm) or 
                    self.mpd_cache.get(sub_file_name + '.ldr') or 
                    self.mpd_cache.get(base_norm + '.ldr') or
                    self.mpd_cache.get(sub_file_name + '.mpd') or
                    self.mpd_cache.get(base_norm + '.mpd')
                )
                if cached_sub is not None:
                    self._parse_dag_from_lines(cached_sub, current_transform=world_matrix)
                elif resolved_path:
                    with open(resolved_path, 'r', encoding='utf-8', errors='ignore') as f:
                        sub_lines = f.readlines()
                    self._parse_dag_from_lines(sub_lines, current_transform=world_matrix)
            else:
                # It's a macro-part (e.g., 3001.dat) or primitive. STOP RECURSION for the DAG.
                # Log this part in SQLite Build_Steps. 
                # The GLB Baker (ldraw_parser.py) will handle fetching the p/ primitives for the mesh later.
                self.record_brick_placement(sub_file_name, world_matrix, color_id)


    def parse_dat_file(self, part_id):
        """
        Parses an LDraw .dat file to extract bounding boxes.
        Executes strictly on CPU via NumPy.
        """
        part_name = part_id.lower()
        if part_name.endswith(".dat"):
            part_name = part_name[:-4]
            
        file_path = os.path.join(self.ldraw_dir, "parts", f"{part_name}.dat")
        if not os.path.exists(file_path):
            file_path = self._resolve_path(f"{part_name}.dat")
            if not file_path:
                print(f"Warning: LDraw part {part_id} missing.")
                return None
        
        vertices = []
        
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                parts = line.strip().split()
                if not parts:
                    continue
                    
                line_type = parts[0]
                # Type 3 (Triangle) and Type 4 (Quadrilateral) lines
                if line_type in ['3', '4']:
                    # Extract coordinates (skipping the color code in parts[1])
                    coords = [float(x) for x in parts[2:]]
                    # Reshape into 3D points
                    points = np.array(coords).reshape(-1, 3)
                    vertices.append(points)

        if not vertices:
            return None

        # Concatenate all vertices and calculate bounding box via CPU RAM
        all_vertices = np.vstack(vertices)
        min_bounds = np.min(all_vertices, axis=0)
        max_bounds = np.max(all_vertices, axis=0)
        
        self.part_cache[part_id] = {
            "Bounding Box": (min_bounds, max_bounds),
            "Vertices": all_vertices
        }
        
        return self.part_cache[part_id]

    def _parse_type_1_matrix(self, parts: list) -> np.ndarray:
        """Converts LDraw Type 1 line into a 4x4 transformation matrix."""
        x, y, z = float(parts[2]), float(parts[3]), float(parts[4])
        a, b, c = float(parts[5]), float(parts[6]), float(parts[7])
        d, e, f = float(parts[8]), float(parts[9]), float(parts[10])
        g, h, i = float(parts[11]), float(parts[12]), float(parts[13])
        
        return np.array([
            [a, b, c, x],
            [d, e, f, y],
            [g, h, i, z],
            [0, 0, 0, 1]
        ], dtype=np.float64)

    def extract_connectivity_nodes(self, part_id):
        """
        Scans for Type 1 sub-file lines indicating studs/anti-studs
        and applies their spatial transformation matrices.
        Supports recursive sub-file traversal.
        """
        part_name = part_id.lower()
        if part_name.endswith(".dat"):
            part_name = part_name[:-4]
            
        file_path = os.path.join(self.ldraw_dir, "parts", f"{part_name}.dat")
        if not os.path.exists(file_path):
            file_path = self._resolve_path(f"{part_name}.dat")
            if not file_path or not os.path.exists(file_path):
                return []
            
        # Call recursive find_connections
        raw_conns = self.find_connections(file_path)
        
        nodes = []
        # Convert raw studs
        for conn in raw_conns["studs"]:
            nodes.append({
                "type": "stud",
                "primitive": conn["primitive"],
                "origin": conn["coordinates"],
                "orientation": conn["orientation"]
            })
        # Convert raw anti-studs
        for conn in raw_conns["anti_studs"]:
            nodes.append({
                "type": "anti-stud",
                "primitive": conn["primitive"],
                "origin": conn["coordinates"],
                "orientation": conn["orientation"]
            })
            
        if part_id not in self.part_cache:
            self.part_cache[part_id] = {}
            
        self.part_cache[part_id]["Connectivity Nodes"] = nodes
        return nodes

if __name__ == "__main__":
    parser = LDrawParser()
    print("Connectivity node extraction logic initialized in CPU RAM.")