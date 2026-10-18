"""Immutable cached candidate comparison; no inference or source mutation."""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '2'
from pathlib import Path
import argparse
import hashlib
import json
import sys
import numpy as np
import trimesh
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from genie3d_api.fusion_evidence import EvidenceBundle, evaluate_mesh, project
from genie3d_api.fusion_geometry import upright_transform
from scripts.diagnostics.fusion_inspect import raster
from scripts.diagnostics.fusion_benchmark import camera


def render_comparison(meshes, labels, path):
    size = 300
    # One shared center/span preserves relative scale and placement differences.
    bounds = np.array([m.bounds for m in meshes])
    lo, hi = bounds[:, 0].min(0), bounds[:, 1].max(0)
    center, span = (lo+hi)/2, max(hi-lo)
    sheet = Image.new('RGB', (size*6, (size+28)*len(meshes)), (24,24,24))
    draw = ImageDraw.Draw(sheet)
    k = np.array([[size*1.4,0,size/2], [0,size*1.4,size/2], [0,0,1.]])
    for row, (mesh, label) in enumerate(zip(meshes, labels)):
        vertices = (mesh.vertices-center)/span
        for col, angle in enumerate(np.deg2rad([0,60,120,180,240,300])):
            e = camera(angle, 2.0)
            uv,z = project(vertices,k,e)
            rgb = raster(uv,z,mesh.faces,np.zeros((len(vertices),2)),np.zeros((1,1,3),np.uint8),
                         mesh.face_normals@e[:3,:3].T,size,False)
            sheet.paste(Image.fromarray(rgb),(col*size,row*(size+28)+28))
            draw.text((col*size+6,row*(size+28)+6), f'{label} / {col+1}',fill='white')
    sheet.save(path)


def run(source, output):
    output.mkdir(parents=True,exist_ok=False)
    state=json.loads((source/'state.json').read_text(encoding='utf-8'))
    evidence=EvidenceBundle.load(source/'evidence.npz')
    priors=[p for p in state['priors'] if p.get('transform') is not None]
    report={'source_reconstruction':state['reconstruction_id'], 'candidates':[], 'selection':'pending visual review'}
    displayed=[]
    transform=None
    for p in priors:
        mesh=trimesh.load(source/p['path'],force='mesh',process=False)
        original_vertices=np.asarray(mesh.vertices).copy()
        mesh.apply_transform(np.asarray(p['transform']))
        if transform is None:
            transform=upright_transform(evidence,mesh)
        quality=evaluate_mesh(mesh,evidence,resolution=128)
        world_name=p['path'].replace('prior-','candidate-world-')
        mesh.export(output/world_name)
        mesh.apply_transform(transform)
        name=p['path'].replace('prior-','candidate-')
        mesh.export(output/name)
        linear=np.asarray(p['transform'])[:3,:3]
        scales=np.linalg.svd(linear,compute_uv=False)
        report['candidates'].append(dict(path=name,world_path=world_name,prior_path=p['path'],source_id=p['source_id'],
            faces=len(mesh.faces),vertices=len(mesh.vertices),watertight=bool(mesh.is_watertight),
            scale_singular_values=scales.tolist(),uniform_registration=bool(np.allclose(scales,scales[0],rtol=1e-4)),
            original_sha256=hashlib.sha256((source/p['path']).read_bytes()).hexdigest(),quality=quality))
        displayed.append(mesh)
        del original_vertices
    render_comparison(displayed,[p['path'] for p in priors],output/'candidates.png')
    report['canonical_transform']=transform.tolist()
    report['settings']= {k:state['settings'].get(k) for k in ('steps','octree_res','seed','guidance')}
    (output/'reference-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({ 'candidates':[(p['path'],p['faces'],p['quality']['objective']) for p in report['candidates']] }),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    run(args.source,args.output)
