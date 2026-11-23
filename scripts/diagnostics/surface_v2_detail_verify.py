"""Locate detail loss at each reconstruction stage using fixed source regions.

Source preservation measurements are not claims of denoising or photo accuracy.
The head/hat masks are explicit diagnostic regions of this saved Y-up panda.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import numpy as np
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.quad_layout_v2 import read_quads,run
from genie3d_api.surfaces.subdivision import build_basis,mesh


def regions(source):
    q=(source.triangles_center-source.bounds[0])/source.extents
    return {'whole':np.ones(len(q),bool),'head_front':(q[:,1]>.56)&(q[:,1]<.85)&(q[:,2]>.5),
            'hat':q[:,1]>.85,'body':(q[:,1]>.18)&(q[:,1]<.55)}


def measure(source,stages,root,samples=1024):
    import psutil
    extent=float(max(source.extents));report=[]
    for name,mask in regions(source).items():
        points,ids=trimesh.sample.sample_surface(source,samples,face_weight=source.area_faces*mask,seed=20261107)
        for label,stage in stages.items():
            distances=[];angles=[]
            for start in range(0,len(points),128):
                q,d,f=trimesh.proximity.closest_point(stage,points[start:start+128])
                dot=np.einsum('ij,ij->i',source.face_normals[ids[start:start+128]],stage.face_normals[f])
                distances.extend(d);angles.extend(np.degrees(np.arccos(np.clip(dot,-1,1))))
            distances=np.asarray(distances);angles=np.asarray(angles)
            np.savez(root/f'{label}-{name}.npz',source_points=points,source_faces=ids,distances=distances,normal_degrees=angles)
            row=dict(stage=label,region=name,samples=samples,p95_distance_fraction=float(np.percentile(distances,95)/extent),
                     rms_distance_fraction=float(np.sqrt(np.mean(distances**2))/extent),median_normal_degrees=float(np.median(angles)),
                     p95_normal_degrees=float(np.percentile(angles,95)))
            report.append(row);print(json.dumps(row),flush=True)
    (root/'measurements.json').write_text(json.dumps({'accepted':False,'scope':'Fixed source preservation by region; not true geometric/photographic accuracy','measurements':report},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output',required=True)
    parser.add_argument('--render',action='store_true');args=parser.parse_args();base=Path(args.input).resolve();root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    part=base/'real-d/panda/part-0';fitted=base/'refit-e/panda/part-0'
    source=load_mesh((part/'original.glb').read_bytes());stages={
        'proxy':load_mesh((part/'analysis/proxy.glb').read_bytes()),'target':load_mesh((part/'target.glb').read_bytes()),
        'fitted':load_mesh((fitted/'proposal.glb').read_bytes())}
    doc=json.loads((fitted/'document.json').read_text());layout=json.loads((part/'layout/layout-report.json').read_text())
    p,q=read_quads(part/'layout'/layout['raw_layout']);assert q.tolist()==doc['faces'];doc['points']=p.tolist()
    basis=build_basis(doc,resolution=5,work_dir=root/'unfitted-basis');stages['unfitted']=mesh(doc,basis)
    views=[{'name':'front','direction':[0,0,1]}, {'name':'threequarter','direction':[1.3,.7,1.6]},
           {'name':'head-front','direction':[0,0,1],'center_fraction':[.5,.77,.5],'zoom':.48},
           {'name':'head-threequarter','direction':[.65,.2,1.6],'center_fraction':[.5,.77,.5],'zoom':.48}]
    inventory=[]
    for label,stage in stages.items():
        stage.export(root/f'{label}.glb');folder=root/label;folder.mkdir()
        for name,model in [('original',source),('proposal',stage)]:
            np.savez(folder/f'{name}.npz',points=model.vertices,faces=model.faces,normals=model.vertex_normals)
        (folder/'manifest.json').write_text(json.dumps({'accepted':False,'stage':label,'parts':[],'views':views},indent=2))
        inventory.append({'stage':label,'triangles':len(stage.faces)})
        if args.render:
            resources=run(['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe','-b','-t','2','-P',Path('scripts/diagnostics/surface_v2_render.py').resolve(),'--','--blender',folder],folder/'blender.log',180)
            (folder/'resources.json').write_text(json.dumps(resources,indent=2))
    (root/'stages.json').write_text(json.dumps(inventory,indent=2));measure(source,stages,root)
