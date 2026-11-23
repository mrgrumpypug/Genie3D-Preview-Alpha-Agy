"""Headless adapter to Blender's existing QuadriFlow implementation.

Only creates a new factory-startup scene from immutable NPZ geometry. No user
blend file is opened, scripts/addons are disabled by the parent invocation.
"""
import sys
from pathlib import Path
import bpy
import numpy as np

args=sys.argv[sys.argv.index('--')+1:]
source,destination,target=args
with np.load(source,allow_pickle=False) as data:
    vertices=data['vertices']
    faces=data['faces']
mesh=bpy.data.meshes.new('surface-source')
mesh.from_pydata(vertices.tolist(),[],faces.tolist())
mesh.update()
obj=bpy.data.objects.new('surface-source',mesh)
bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
result=bpy.ops.object.quadriflow_remesh(target_faces=int(target), seed=0,
    use_mesh_symmetry=False,use_preserve_sharp=True,use_preserve_boundary=True)
if 'FINISHED' not in result:raise RuntimeError('QuadriFlow did not complete')
if not len(obj.data.polygons) or any(len(p.vertices)!=4 for p in obj.data.polygons):
    raise RuntimeError('QuadriFlow did not produce a complete quad layout')
np.savez(destination,vertices=np.asarray([v.co[:] for v in obj.data.vertices],dtype=np.float64),
    quads=np.asarray([p.vertices[:] for p in obj.data.polygons],dtype=np.int32),
    engine=np.asarray(['Blender '+bpy.app.version_string+' QuadriFlow']))
print('SURFACE_LAYOUT_COMPLETE',len(obj.data.vertices),len(obj.data.polygons),flush=True)
