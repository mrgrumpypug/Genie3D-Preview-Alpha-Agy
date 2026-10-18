import trimesh
import numpy as np

def convert_mesh_to_lego_voxels(mesh_filepath, resolution=None):
    """
    Takes a universal 3D mesh (which is already scaled in real-world centimeters)
    and converts it into a dense 3D boolean voxel grid using LEGO proportions:
    - Horizontal unit = 1.6 cm (representing a 2x2 stud footprint, i.e. 2 * 0.8 cm)
    - Vertical unit = 0.96 cm (representing a standard brick height)
    """
    print(f"[*] Loading 3D Mesh for voxelization: {mesh_filepath}")
    mesh = trimesh.load(mesh_filepath, force='mesh')
    
    mesh_dim_x, mesh_dim_y, mesh_dim_z = mesh.extents
    
    # Calculate target voxel counts based on physical LEGO units (1.6cm horizontal, 0.96cm vertical)
    target_voxels_x = max(1, int(mesh_dim_x / 1.6))
    target_voxels_y = max(1, int(mesh_dim_y / 1.6))
    target_voxels_z = max(1, int(mesh_dim_z / 0.96))
    
    print(f"[*] Mesh physical bounds: {mesh_dim_x:.2f}x{mesh_dim_y:.2f}x{mesh_dim_z:.2f} cm")
    print(f"[*] Enforcing target voxel resolution: {target_voxels_x}x{target_voxels_y}x{target_voxels_z}")
    
    # Scale anisotropically so that the dimensions match the target voxel counts exactly at pitch=1.0
    scale_matrix = np.diag([
        target_voxels_x / mesh_dim_x if mesh_dim_x > 0 else 1.0,
        target_voxels_y / mesh_dim_y if mesh_dim_y > 0 else 1.0,
        target_voxels_z / mesh_dim_z if mesh_dim_z > 0 else 1.0,
        1.0
    ])
    mesh.apply_transform(scale_matrix)
    
    print("[*] Voxelizing full 3D geometry with pitch=1.0...")
    # Convert mesh to a solid voxel grid with pitch=1.0 in the scaled space
    # Every voxel cell in the resulting matrix represents a 1.6cm x 1.6cm x 0.96cm space
    voxel_grid = mesh.voxelized(pitch=1.0).fill()
    
    # Return a 3D numpy array (X, Y, Z) where True = Solid, False = Air
    return voxel_grid.matrix

