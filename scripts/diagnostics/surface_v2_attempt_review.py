"""Render an actual rejected fit with native derivative normals and edge wire."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.subdivision import build_basis,mesh,render_resolution,document,validate
from genie3d_api.surfaces.validity_v2 import audit
from genie3d_api.surfaces.quad_layout_v2 import run
from scripts.diagnostics.surface_v2_render import prepare
from scripts.diagnostics.surface_v2_relief_verify import REGIONS,depth,retention


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--output',required=True)
    p.add_argument('--iteration',type=int,default=0);p.add_argument('--panda',action='store_true')
    p.add_argument('--layout',action='store_true',help='Inspect an explicitly rejected unfitted layout instead of a solver attempt')
    args=p.parse_args()
    source=Path(args.input).resolve();root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    if args.layout:
        attempt=source/'layout.npz';data=np.load(attempt);doc=document(data['points'],data['faces'])
        stage='Unfitted layout rejected for changed source topology'
    else:
        attempt=source/'fit'/f'attempt-{args.iteration}.json';doc=json.loads(attempt.read_text());stage='Rejected solver attempt'
    (root/'document.json').write_text(json.dumps(doc,separators=(',',':')));shutil.copyfile(source/'original.glb',root/'original.glb')
    basis=build_basis(doc,resolution=render_resolution(doc),work_dir=root/'tessellation')
    proposal=mesh(doc,basis);proposal.export(root/'proposal.glb');quality=audit(doc,basis,root/'audit')
    prepare(root,root/'render',root/'audit');manifest=json.loads((root/'render/manifest.json').read_text())
    if args.panda:
        manifest['views']=[dict(name='front',direction=[0,0,1]),dict(name='threequarter',direction=[1.3,.7,1.6]),
            dict(name='head-front',direction=[0,0,1],center_fraction=[.5,.77,.5],zoom=.48),
            dict(name='head-threequarter',direction=[.65,.2,1.6],center_fraction=[.5,.77,.5],zoom=.48)]
    manifest['warning']=stage+' for inspection only; native analytic normals and actual evaluated edges'
    (root/'render/manifest.json').write_text(json.dumps(manifest,indent=2))
    if args.panda:
        original=load_mesh((root/'original.glb').read_bytes());measurements={}
        for name,region in REGIONS.items():
            reference=depth(original,original,region);candidate=depth(proposal,original,region)
            np.savez(root/f'{name}-depth.npz',source_depth=reference,candidate_depth=candidate)
            try:measurements[name]=retention(reference,candidate,max(original.extents))
            except ValueError as error:measurements[name]={'unqualified':str(error)}
        (root/'relief.json').write_text(json.dumps(measurements,indent=2))
    resources=run(['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe','-b','-t','2','--python-exit-code','1',
        '-P',ROOT/'scripts/diagnostics/surface_v2_render.py','--','--blender',root/'render'],root/'render/worker.log',180)
    original=load_mesh((root/'original.glb').read_bytes());topology=validate(doc)
    report=dict(accepted=False,status='rejected-inspection',stage=stage,iteration=None if args.layout else args.iteration,source=str(source),
        source_topology=dict(euler=int(original.euler_number),watertight=bool(original.is_watertight)),
        control_topology=dict(euler=topology['euler_number'],boundary_edges=topology['boundary_edges']),
        attempt_sha256=hashlib.sha256(attempt.read_bytes()).hexdigest(),audit=quality,render_resources=resources,
        warning='A successful render or better preservation does not accept this fit')
    (root/'report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(dict(accepted=False,contacts=quality['self_intersecting_face_count'],controls=len(doc['points']),quads=len(doc['faces']))))
