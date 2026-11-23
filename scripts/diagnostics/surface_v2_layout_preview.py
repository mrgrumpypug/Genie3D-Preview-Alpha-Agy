"""Expose a failed saved layout for inspection, never as a delivered fit."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.quad_layout_v2 import read_quads
from genie3d_api.surfaces.rebuild_v2 import attach_features
from genie3d_api.surfaces.subdivision import document,build_basis,mesh


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output',required=True)
    args=parser.parse_args();source=Path(args.input).resolve();root=Path(args.output).resolve()
    inventory=json.loads((source/'components.json').read_text())
    if len(inventory)!=1:raise ValueError('Only a complete single-component saved layout can be inspected here')
    old=source/'part-0';layout=json.loads((old/'layout/layout-report.json').read_text())
    points,quads=read_quads(old/'layout'/layout['raw_layout'])
    doc=attach_features(document(points,quads),json.loads((old/'features.json').read_text()),load_mesh((old/'target.glb').read_bytes()))
    root.mkdir(parents=True,exist_ok=False);part=root/'part-0';part.mkdir()
    shutil.copyfile(source/'original.glb',root/'original.glb')
    resolution=max(2,min(12,int(np.sqrt(180000/len(quads)))-1))
    basis=build_basis(doc,resolution=resolution,work_dir=part/'tessellation')
    proposal=mesh(doc,basis);proposal.export(part/'proposal.glb');proposal.export(root/'proposal.glb')
    (part/'document.json').write_text(json.dumps(doc,separators=(',',':')))
    (root/'documents.json').write_text(json.dumps([doc],separators=(',',':')))
    report=dict(status='rejected',accepted=False,stage='Unfitted layout — fitting failed',source_replay=str(source),
                reason='Inspection only: this initial limit surface has collisions and the fitting attempts failed validation',
                components=[dict(controls=len(points),base_quads=len(quads),layout=layout)])
    (root/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps({'status':'rejected','accepted':False,'quads':len(quads)}))
