import numpy as np
import trimesh
from genie3d_api.geometry_transplant import SurfaceIntegrator, MeshTransplantEngine

print("Creating dummy mesh...")
mesh = trimesh.creation.box()
mesh.vertices *= 0.5
print(f"Mesh has {len(mesh.vertices)} vertices and {len(mesh.faces)} faces")

print("Creating dummy normal map...")
normal_map = np.zeros((512, 512, 3), dtype=np.float32)
normal_map[:, :, 2] = 1.0

print("Testing SurfaceIntegrator...")
integrator = SurfaceIntegrator(normal_map)
Z = integrator.solve_wei_klette()
print(f"Heightfield generated: {Z.shape}")

print("Testing MeshTransplantEngine...")
engine = MeshTransplantEngine(mesh)
try:
    _tri_mesh = engine.apply_transplant(
        heightfield=Z,
        crop_box_normalized=(0.0, 0.0, 1.0, 1.0),
        max_displacement=0.015,
        feather_radius=35,
        subdivide_mesh=True
    )
    print("Transplant successful!")
    print(f"New mesh has {len(_tri_mesh.vertices)} vertices and {len(_tri_mesh.faces)} faces")
except Exception as e:
    print(f"Error during transplant: {e}")
    import traceback
    traceback.print_exc()

