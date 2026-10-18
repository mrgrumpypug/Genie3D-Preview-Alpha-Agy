import os
import numpy as np
from scipy.ndimage import binary_erosion
from scripts.brick_optimizer import fill_with_lego_bricks

def get_ldraw_part_name(size):
    dx, dy, dz = size
    if (dx == 4 and dy == 2) or (dx == 2 and dy == 4):
        return "3001.dat"
    elif dx == 2 and dy == 2:
        return "3003.dat"
    elif (dx == 4 and dy == 1) or (dx == 1 and dy == 4):
        return "3010.dat"
    elif (dx == 2 and dy == 1) or (dx == 1 and dy == 2):
        return "3004.dat"
    elif dx == 1 and dy == 1:
        return "3005.dat"
    else:
        return "3005.dat"

def segment_shell_and_interior(voxel_grid):
    """
    Splits a 3D boolean voxel grid into two distinct grids:
    1. The exterior visible shell (for glass, smooth slopes, details)
    2. The hidden interior core (for cheap, greedy structural bricks)
    """
    print("[*] Running 3D Morphological Erosion...")
    
    # 1. Define the 3D Von Neumann kernel (Face adjacency only)
    structuring_element = np.array([
        [[False, False, False], [False, True,  False], [False, False, False]],
        [[False, True,  False], [True,  True,  True ], [False, True,  False]],
        [[False, False, False], [False, True,  False], [False, False, False]]
    ], dtype=bool)

    # 2. Erode the grid. 
    # This strips away the outer layer, leaving strictly the hidden interior.
    interior_voxels = binary_erosion(voxel_grid, structure=structuring_element)

    # 3. XOR Subtraction. 
    # Original Grid minus the Interior equals the Exterior Shell.
    exterior_shell = voxel_grid ^ interior_voxels

    return exterior_shell, interior_voxels


class SemanticAssembler:
    def __init__(self, voxel_grid, knowledge_recipe, image_filepath=None):
        self.grid = voxel_grid.copy()
        self.recipe = knowledge_recipe
        self.placed_parts = []
        
        # Grid Dimensions (X, Y, Z)
        self.max_x, self.max_y, self.max_z = self.grid.shape
        self.hidden_interior = np.zeros_like(self.grid)
        
        # Load the color map from the original image if available
        self.color_map = None
        if image_filepath and os.path.exists(image_filepath):
            try:
                from PIL import Image
                img = Image.open(image_filepath)
                # Composite transparent images over a solid white background to avoid transparent pixels turning black
                if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    alpha = img.split()[-1]
                    background.paste(img, mask=alpha)
                    img = background
                else:
                    img = img.convert("RGB")
                    
                # Resize image to match the horizontal resolution of the voxel grid (max_x, max_y)
                img = img.resize((self.max_x, self.max_y), Image.Resampling.LANCZOS)
                self.color_map = np.array(img)
                print(f"[*] Loaded image color map of size {self.color_map.shape} for voxel color-matching")
            except Exception as e:
                print(f"[!] Failed to load image color map: {e}")

    def run_assembly_pipeline(self):
        """Executes the top-down assembly based on the Knowledge Graph recipe."""
        print(f"[*] Starting Semantic Assembly for: {self.recipe.get('primary_category', 'unknown')}")
        
        # 1. Place specialized sub-assemblies FIRST (e.g., Wheels, Technic joints)
        self._place_mechanical_assemblies()
        
        # 2. Place exterior details (e.g., Glass panes, curved slopes)
        self._place_exterior_shell()
        
        # 3. Fill the remaining internal volume with standard structural bricks
        self._fill_structural_interior()
        
        return self.placed_parts

    def get_color_for_voxel(self, x, y):
        """Samples the pixel color from the loaded image at coordinate (x, y) and maps to closest LEGO color."""
        # Standard Lego colors registry
        lego_colors = [
            {"color": "#111111", "color_code": 0, "rgb": (17, 17, 17)},       # Black
            {"color": "#3498db", "color_code": 1, "rgb": (52, 152, 219)},     # Blue
            {"color": "#27ae60", "color_code": 2, "rgb": (39, 174, 96)},      # Green
            {"color": "#e74c3c", "color_code": 4, "rgb": (231, 76, 60)},      # Red
            {"color": "#95a5a6", "color_code": 7, "rgb": (149, 165, 166)},    # Gray
            {"color": "#f1c40f", "color_code": 14, "rgb": (241, 196, 15)},     # Yellow
            {"color": "#ffffff", "color_code": 15, "rgb": (255, 255, 255)},    # White
            {"color": "#e67e22", "color_code": 25, "rgb": (230, 126, 34)},     # Orange
        ]
        
        if self.color_map is not None:
            # Map bottom-up voxel coordinate y to top-down PIL coordinate row
            row = min(max(0, self.max_y - 1 - int(y)), self.max_y - 1)
            col = min(max(0, int(x)), self.max_x - 1)
            
            # Cast to int to prevent numpy uint8 subtract overflow warnings
            r, g, b = map(int, self.color_map[row, col])
            
            # Find closest LEGO color
            best_lc = lego_colors[0]
            min_dist = float('inf')
            for lc in lego_colors:
                dist = (r - lc["rgb"][0])**2 + (g - lc["rgb"][1])**2 + (b - lc["rgb"][2])**2
                if dist < min_dist:
                    min_dist = dist
                    best_lc = lc
            return best_lc["color"], best_lc["color_code"]
            
        return None, None

    def _place_mechanical_assemblies(self):
        """Identifies the base of the model and injects known mechanical parts like wheels only for vehicles."""
        category = self.recipe.get('primary_category', '').lower()
        
        # Only inject wheels/bogeys if it is a vehicle category
        is_vehicle = "train" in category or "tram" in category or "car" in category or "bus" in category
        if is_vehicle:
            print("    -> Injecting mechanical wheel sub-assemblies at Z-base...")
            # Find active voxels
            active_voxels = np.argwhere(self.grid)
            if len(active_voxels) > 0:
                z_min = active_voxels[:, 2].min()
                # Find bounding box of lowest layer
                lowest_voxels = active_voxels[active_voxels[:, 2] == z_min]
                x_min, x_max = lowest_voxels[:, 0].min(), lowest_voxels[:, 0].max()
                y_min, y_max = lowest_voxels[:, 1].min(), lowest_voxels[:, 1].max()
                
                # Check if size is sufficient to place wheels
                if (x_max - x_min) >= 4 and (y_max - y_min) >= 4:
                    wheel_positions = [
                        (x_min + 1, y_min, z_min),
                        (x_max - 2, y_min, z_min),
                        (x_min + 1, y_max - 1, z_min),
                        (x_max - 2, y_max - 1, z_min)
                    ]
                    for pos in wheel_positions:
                        self.placed_parts.append({
                            'position': pos,
                            'size': (2, 2, 1),
                            'color': '#111111',
                            'color_code': 0,
                            'part_type': 'wheel',
                            'part_name': '30285.dat'
                        })
                        # Carve out the wheel space in the grid
                        wx, wy, wz = pos
                        self.grid[wx:wx+2, wy:wy+2, wz:wz+1] = False

    def _place_exterior_shell(self):
        """Scans the outer perimeter of the voxel grid for surface detailing."""
        print("    -> Generating smooth exterior shell...")
        
        # Calculate the mathematical boundary
        shell_grid, interior_grid = segment_shell_and_interior(self.grid)
        self.hidden_interior = interior_grid
        
        # Optimize shell grid into bricks
        shell_bricks = fill_with_lego_bricks(shell_grid)
        
        # Setup defaults based on category
        primary_color = '#e74c3c'  # default red
        primary_code = 4
        
        category = self.recipe.get('primary_category', '').lower()
        if "tram" in category:
            primary_color = '#e74c3c'
            primary_code = 4
        elif "car" in category:
            primary_color = '#3498db'
            primary_code = 1
        elif "bus" in category:
            primary_color = '#e67e22'
            primary_code = 25
        elif "pikachu" in category or "pokemon" in category:
            primary_color = '#f1c40f'  # Pikachu Yellow
            primary_code = 14
            
        for b in shell_bricks:
            bx, by, bz = b['position']
            dx, dy, _ = b['size']
            
            # 1. Sample voxel center color from the image color map
            sample_x = bx + dx / 2.0
            sample_y = by + dy / 2.0
            color, code = self.get_color_for_voxel(sample_x, sample_y)
            
            # Map background bleed (white color code 15) to the primary foreground color
            if code == 15 or color is None:
                color = primary_color
                code = primary_code
                
            is_window = False
            # Place translucent window panels at Z=2,3 only for transit vehicle categories
            is_transit_vehicle = "tram" in category or "bus" in category or "train" in category
            if is_transit_vehicle and bz in [2, 3] and code != 47:
                is_window = True
                
            if is_window:
                self.placed_parts.append({
                    'position': (bx, by, bz),
                    'size': b['size'],
                    'color': '#85C1E9',
                    'color_code': 47,
                    'part_type': 'window',
                    'part_name': get_ldraw_part_name(b['size'])
                })
            else:
                self.placed_parts.append({
                    'position': (bx, by, bz),
                    'size': b['size'],
                    'color': color,
                    'color_code': code,
                    'part_type': 'brick',
                    'part_name': get_ldraw_part_name(b['size'])
                })

    def _fill_structural_interior(self):
        """Runs the greedy algorithm only on the remaining, unseen internal volume."""
        print("    -> Consolidating remaining volume into structural bricks...")
        
        interior_bricks = fill_with_lego_bricks(self.hidden_interior)
        for b in interior_bricks:
            bx, by, bz = b['position']
            self.placed_parts.append({
                'position': (bx, by, bz),
                'size': b['size'],
                'color': '#95a5a6',  # grey structural support
                'color_code': 7,
                'part_type': 'brick',
                'part_name': get_ldraw_part_name(b['size'])
            })
