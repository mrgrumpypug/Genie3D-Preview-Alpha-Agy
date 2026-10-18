import cv2
import numpy as np
import trimesh
import argparse
import os

def extract_displacement_map(image_path, output_map_path):
    """
    Step 1: 2D Detail Extraction (The "Machine Vision" Layer)
    """
    # Load original 2D image in grayscale
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"Could not load image at {image_path}")
        
    # Apply CLAHE to isolate facial features and sharp edges
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    cl1 = clahe.apply(img)
    
    # Run deterministic edge-detection (Laplacian) to get high-frequency details
    laplacian = cv2.Laplacian(cl1, cv2.CV_64F)
    
    # Normalize map so flat areas are 50% gray (128), raised white (255), recessed black (0)
    max_val = np.max(np.abs(laplacian))
    if max_val == 0:
        max_val = 1
        
    # Scale to [-127, 127] and shift to [0, 255]
    scaled = (laplacian / max_val) * 127.0
    disp_map = np.clip(scaled + 128, 0, 255).astype(np.uint8)
    
    # Save the map
    cv2.imwrite(output_map_path, disp_map)
    print(f"Displacement map saved to {output_map_path}")
    
    return disp_map

def bake_displacement_to_mesh(mesh_path, disp_map, output_mesh_path, extrusion_scale=0.05, front_normal_threshold=0.5):
    """
    Step 2: Mesh Tessellation & Vertex Baking
    """
    # Load generated mesh
    mesh = trimesh.load(mesh_path, force='mesh')
    
    # Ensure normals are available
    if not hasattr(mesh, 'vertex_normals') or mesh.vertex_normals is None or len(mesh.vertex_normals) == 0:
        mesh.vertex_normals
        
    # Subdivide mesh to increase geometry resolution
    # Note: Subdividing the entire mesh avoids T-junctions
    vertices, faces = trimesh.remesh.subdivide(mesh.vertices, mesh.faces)
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
    
    # Get bounding box for planar projection
    min_x, min_y, _ = np.min(mesh.vertices, axis=0)
    max_x, max_y, _ = np.max(mesh.vertices, axis=0)
    range_x = max_x - min_x
    range_y = max_y - min_y
    if range_x == 0: range_x = 1.0
    if range_y == 0: range_y = 1.0
    
    h, w = disp_map.shape
    
    new_vertices = mesh.vertices.copy()
    normals = mesh.vertex_normals
    
    for i in range(len(new_vertices)):
        v = new_vertices[i]
        n = normals[i]
        
        # A vertex is "front facing" if its normal points towards +Z
        if n[2] > front_normal_threshold:
            # Orthographic projection mapping on XY axis
            u = (v[0] - min_x) / range_x
            v_uv = (max_y - v[1]) / range_y  # Image Y is top-down
            
            px = int(np.clip(u * w, 0, w - 1))
            py = int(np.clip(v_uv * h, 0, h - 1))
            
            intensity = disp_map[py, px]
            
            # Normalize intensity (0 to 255) to displacement (-1 to 1)
            displacement = (intensity - 128.0) / 127.5
            
            # Bake displacement
            new_vertices[i] += n * (displacement * extrusion_scale)
            
    mesh.vertices = new_vertices
    mesh.export(output_mesh_path)
    print(f"Baked mesh saved to {output_mesh_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract detail map and bake it to 3D mesh via camera projection.")
    parser.add_argument("--image", type=str, required=True, help="Path to original 2D image")
    parser.add_argument("--mesh", type=str, required=True, help="Path to input 3D mesh (.obj or .glb)")
    parser.add_argument("--out_mesh", type=str, required=True, help="Path for output mesh")
    parser.add_argument("--out_map", type=str, default="disp_map.png", help="Path for output displacement map")
    parser.add_argument("--scale", type=float, default=0.05, help="Detail extrusion scale")
    
    args = parser.parse_args()
    
    disp_map = extract_displacement_map(args.image, args.out_map)
    bake_displacement_to_mesh(args.mesh, disp_map, args.out_mesh, extrusion_scale=args.scale)
