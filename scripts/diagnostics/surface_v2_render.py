"""CPU scientific views of saved geometry and actual evaluated patch edges.

Run preparation in the project venv, then the generated worker with Blender.
This renders geometry directly; it does not navigate/open the offline HTML.
"""
import argparse
import json
from pathlib import Path
import struct
import sys


def prepare(source, output, collision_audit=None):
    import numpy as np
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from genie3d_api.surfaces.document import load_mesh
    from genie3d_api.surfaces.subdivision import grid_layout
    source=source.resolve();output.mkdir(parents=True,exist_ok=False)
    manifest={'source':str(source),'accepted':False,'parts':[]}
    for name in ('original','proposal'):
        model=load_mesh((source/f'{name}.glb').read_bytes())
        np.savez(output/f'{name}.npz',points=model.vertices,faces=model.faces,normals=model.vertex_normals)
    parts=sorted(source.glob('part-*')) if (source/'documents.json').exists() else [source]
    for i,part in enumerate(parts):
        doc=json.loads((part/'document.json').read_text())
        with (part/'tessellation/basis.bin').open('rb') as f:
            if f.read(8)!=b'GNSUBD2\0':raise ValueError('Unknown native basis')
            nv,ns,nnz,level=struct.unpack('<4I',f.read(16));f.seek(24+4*(ns+1)+28*nnz)
            points=np.fromfile(f,dtype='<f8',count=ns*3).reshape(-1,3)
        resolution=round(np.sqrt(ns/len(doc['faces'])))-1
        edges=grid_layout(doc,resolution)['edges']
        np.save(output/f'wire-{i}.npy',points[[e['rows'] for e in edges]])
        manifest['parts'].append({'file':f'wire-{i}.npy','controls':len(doc['points']),'quads':len(doc['faces'])})
    if collision_audit is not None:
        audit=json.loads((collision_audit/'native.json').read_text())
        saved=np.load(collision_audit/'mesh.npz');ids=np.asarray(audit['self_intersecting_faces'],dtype=int)
        contacts=saved['vertices'][saved['faces'][ids]].mean(axis=1)
        np.save(output/'contacts.npy',contacts)
        manifest['contact_markers']=dict(count=len(contacts),meaning='Centroids of intersecting triangles, not exact contact positions')
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2))


def render(root):
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH'
    scene.render.resolution_x=900;scene.render.resolution_y=760;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL'
    scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
    scene.display.shading.cavity_type='BOTH';scene.display.shading.background_type='WORLD'
    scene.world.color=(.82,.84,.87);scene.view_settings.view_transform='Standard'
    material=bpy.data.materials.new('neutral clay');material.diffuse_color=(.63,.68,.72,1)
    ink=bpy.data.materials.new('evaluated edges');ink.diffuse_color=(.018,.025,.035,1)
    models={};bounds=None
    for name in ('original','proposal'):
        data=np.load(root/f'{name}.npz');p=data['points'];faces=data['faces']
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(p.tolist(),[],faces.tolist());mesh.update()
        obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj);obj.data.materials.append(material)
        for poly in mesh.polygons:poly.use_smooth=True
        mesh.normals_split_custom_set_from_vertices(data['normals'].tolist())
        models[name]=obj
        if name=='original':bounds=(p.min(axis=0),p.max(axis=0))
    lower,upper=bounds;center=(lower+upper)/2;extent=float(max(upper-lower));wires=[]
    manifest=json.loads((root/'manifest.json').read_text())
    for part in manifest['parts']:
        lines=np.load(root/part['file']);curve=bpy.data.curves.new(part['file'],'CURVE');curve.dimensions='3D'
        curve.bevel_depth=extent*.00045;curve.bevel_resolution=0;curve.resolution_u=1
        for line in lines:
            spline=curve.splines.new('POLY');spline.points.add(len(line)-1)
            spline.points.foreach_set('co',np.column_stack([line,np.ones(len(line))]).ravel())
        obj=bpy.data.objects.new(part['file'],curve);scene.collection.objects.link(obj);curve.materials.append(ink);wires.append(obj)
    markers=[]
    if (root/'contacts.npy').exists():
        red=bpy.data.materials.new('collision markers');red.diffuse_color=(.95,.035,.018,1)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=extent*.003)
        seed=bpy.context.object;marker_mesh=seed.data;marker_mesh.materials.append(red)
        bpy.data.objects.remove(seed,do_unlink=True)
        for point in np.load(root/'contacts.npy'):
            obj=bpy.data.objects.new('intersecting triangle centroid',marker_mesh);scene.collection.objects.link(obj);obj.location=point;markers.append(obj)
    camera=bpy.data.objects.new('camera',bpy.data.cameras.new('camera'));scene.collection.objects.link(camera);scene.camera=camera
    camera.data.type='ORTHO';camera.data.ortho_scale=extent*1.36;camera.data.clip_start=extent*.001;camera.data.clip_end=extent*100
    # Model coordinates remain glTF Y-up, without import/export axis transforms.
    views=manifest.get('views',[{'name':'front','direction':[0,0,1]},{'name':'threequarter','direction':[1.3,.7,1.6]}]);rendered=0
    for spec in views:
        view=spec['name'];direction=spec['direction'];target=lower+(upper-lower)*np.asarray(spec.get('center_fraction',[.5,.5,.5]))
        camera.data.ortho_scale=extent*1.36*spec.get('zoom',1.)
        camera.location=Vector(target)+Vector(direction).normalized()*extent*4
        backward=(camera.location-Vector(target)).normalized()
        right=Vector((0,1,0)).cross(backward).normalized();up=backward.cross(right)
        camera.rotation_euler=Matrix((right,up,backward)).transposed().to_euler()
        for mode in ('original','proposal')+(('wireframe',) if wires else ())+(('contacts',) if markers else ()):
            scene.display.shading.show_xray=mode=='contacts';scene.display.shading.xray_alpha=.2
            models['original'].hide_render=mode!='original';models['proposal'].hide_render=mode=='original'
            for wire in wires:wire.hide_render=mode!='wireframe'
            for marker in markers:marker.hide_render=mode!='contacts'
            scene.render.filepath=str(root/f'{view}-{mode}.png');bpy.ops.render.render(write_still=True);rendered+=1
    (root/'render-report.json').write_text(json.dumps({'status':'rendered','accepted':False,'engine':'BLENDER_WORKBENCH','views':rendered,'wire':'native evaluated base-quad edges; separate from control cage'},indent=2))


if __name__=='__main__':
    if '--blender' in sys.argv:
        render(Path(sys.argv[sys.argv.index('--blender')+1]).resolve())
    else:
        parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output',required=True)
        parser.add_argument('--collision-audit');args=parser.parse_args()
        prepare(Path(args.input),Path(args.output),Path(args.collision_audit) if args.collision_audit else None)
