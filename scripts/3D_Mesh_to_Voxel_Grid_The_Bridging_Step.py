import numpy as np
import trimesh

def convert_mesh_to_lego_voxels(obj_filepath: str, unit_scale: float = 1.0) -> np.ndarray:
    """
    Converts a 3D mesh into a localized 3D voxel grid where each voxel 
    represents a standard 1x1 LEGO brick (8mm x 8mm x 9.6mm).
    
    Args:
        obj_filepath (str): Path to the input .obj file.
        unit_scale (float): Multiplier to ensure the mesh is in millimeters 
                            (e.g., if mesh is in meters, unit_scale=1000.0).
                            
    Returns:
        np.ndarray: 3D numpy array of ints (1 for solid space, 0 for empty space).
    """
    # Load the 3D mesh (forces multiple meshes in an OBJ into a single Trimesh object)
    mesh = trimesh.load(obj_filepath, force='mesh')
    
    # Scale mesh to millimeters if needed
    if unit_scale != 1.0:
        mesh.apply_scale(unit_scale)
    
    # Parametrically defined dimensions of a 1x1 LEGO brick in mm
    voxel_dim_x = 8.0
    voxel_dim_y = 8.0
    voxel_dim_z = 9.6
    
    # Trimesh natively generates isotropic (cubic) voxels.
    # To create an anisotropic grid matching LEGO dimensions, we apply an inverse 
    # non-uniform scaling to the mesh. This transforms the coordinate space so that 
    # an 8 x 8 x 9.6 mm volume becomes exactly a 1 x 1 x 1 unit cube.
    scale_matrix = np.eye(4)
    scale_matrix[0, 0] = 1.0 / voxel_dim_x
    scale_matrix[1, 1] = 1.0 / voxel_dim_y
    scale_matrix[2, 2] = 1.0 / voxel_dim_z
    mesh.apply_transform(scale_matrix)
    
    # Voxelize the transformed mesh with a unit pitch (1.0).
    # The 'ray' method counts ray intersections to accurately determine inside/outside (solid/empty).
    voxel_grid = mesh.voxelized(pitch=1.0, method='ray')
    
    # Fill internal holes to ensure solid interior, correcting minor issues from generative models (e.g., TripoSR)
    try:
        voxel_grid = voxel_grid.fill()
    except Exception:
        # Fallback if fill fails due to severe mesh irregularities
        pass
        
    # Extract the 3D boolean matrix and convert to an integer array (1s and 0s)
    voxel_array = voxel_grid.matrix.astype(np.int8)
    
    return voxel_array

if __name__ == "__main__":
    # Example usage for backend integration
    # input_mesh_path = "triposr_output.obj"
    # lego_voxel_grid = convert_mesh_to_lego_voxels(input_mesh_path)
    pass