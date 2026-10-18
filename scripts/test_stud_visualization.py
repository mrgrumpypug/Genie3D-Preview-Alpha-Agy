import os
import sys
import gc
import numpy as np
import pyvista as pv

# Ensure scripts directory is on path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from LDraw_Parser_and_Connectivity_Logic import LDrawParser

def test_visualization(part_id="3001"):
    parser = LDrawParser(ldraw_dir="ldraw")
    
    # 1. Parse bounding box and connectivity nodes (CPU RAM)
    bounds_data = parser.parse_dat_file(part_id)
    nodes = parser.extract_connectivity_nodes(part_id)
    
    print(f"--- Parsing Part: {part_id} ---")
    if bounds_data:
        min_b, max_b = bounds_data["Bounding Box"]
        print(f"Bounding Box Min: {min_b}, Max: {max_b}")
    else:
        print("Part file not found. Generating synthetic mock nodes for validation.")
        # Fallback synthetic nodes for headless testing if ldraw directory isn't populated
        nodes = [
            {"type": "stud", "origin": np.array([-10.0, -20.0, 0.0])},
            {"type": "stud", "origin": np.array([10.0, -20.0, 0.0])},
            {"type": "stud", "origin": np.array([-10.0, 20.0, 0.0])},
            {"type": "stud", "origin": np.array([10.0, 20.0, 0.0])},
        ]
        min_b, max_b = np.array([-20, -40, -10]), np.array([20, 40, 10])

    print(f"Extracted {len(nodes)} connectivity nodes.")

    # 2. Build PyVista render objects (CPU-side Mesh Assembly)
    plotter = pv.Plotter(off_screen=False, title=f"BrickGenius - Connectivity Verification [{part_id}]")
    
    # Render Bounding Box Wireframe
    bbox = pv.Box(bounds=(min_b[0], max_b[0], min_b[1], max_b[1], min_b[2], max_b[2]))
    plotter.add_mesh(bbox, color="cyan", style="wireframe", line_width=2, label="Part Bounding Box")
    
    # Render Stud Coordinates as Sphere Glyphs
    stud_origins = [node["origin"] for node in nodes if node["type"] == "stud"]
    if stud_origins:
        points = np.array(stud_origins)
        point_cloud = pv.PolyData(points)
        spheres = point_cloud.glyph(geom=pv.Sphere(radius=2.0), scale=False)
        plotter.add_mesh(spheres, color="gold", render_points_as_spheres=True, label="Stud Nodes")
        
    plotter.add_legend()
    plotter.add_axes()
    plotter.show()

    # 3. Aggressive Memory Cleanup
    gc.collect()

if __name__ == "__main__":
    test_visualization()
