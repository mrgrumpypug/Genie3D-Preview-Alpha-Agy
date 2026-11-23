"""Experimental dense-source feature anchors and bounded adaptive quad fit.

No production route is changed. Reuse other completed components explicitly;
the resulting assembly still requires full collision and visual/detail audits.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import time
import numpy as np
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.subdivision import build_basis,mesh,MAX_FACES,MAX_POINTS,render_resolution
from genie3d_api.surfaces.detail_v2 import source_anchors
from genie3d_api.surfaces.refine_v2 import plan,refine,subdivide
from genie3d_api.surfaces.rebuild_v2 import fit


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--seed',required=True);parser.add_argument('--output',required=True)
    parser.add_argument('--no-refine',action='store_true');parser.add_argument('--anchors',type=int,default=20000)
    parser.add_argument('--control-level',action='store_true',help='Refine a full Catmull-Clark control level instead of changing local transitions')
    args=parser.parse_args();source=Path(args.input).resolve();seed=Path(args.seed).resolve();root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    started=time.monotonic();docs=json.loads((seed/'documents.json').read_text());doc=deepcopy(docs[0]);report={'status':'running','accepted':False,'source':str(source),'seed':str(seed)}
    try:
        part=root/'part-0';part.mkdir();dense=load_mesh((source/'part-0/original.glb').read_bytes());target=load_mesh((source/'part-0/target.glb').read_bytes())
        shutil.copyfile(source/'original.glb',root/'original.glb');shutil.copyfile(source/'part-0/original.glb',part/'original.glb')
        if args.control_level:
            doc,refinement=subdivide(doc);report['refinement']=refinement
            print(json.dumps(refinement),flush=True)
        elif not args.no_refine:
            resolution=render_resolution(doc)
            basis=build_basis(doc,resolution=resolution,work_dir=root/'selection-basis')
            _,_,_,scores,evidence=source_anchors(doc,dense,basis,root/'selection-evidence',count=12000)
            ranked=np.argsort(-scores,kind='stable');trials=[];best=None;best_gain=-1
            for count in range(16,min(512,len(ranked))+1,16):
                selected=ranked[:count].tolist();candidate=plan(doc,selected)
                m=np.asarray(candidate['masks']);children=np.where(m==0,1,np.where(m==15,4,np.where((m==5)|(m==10),2,3)))
                gain=float(np.sum(scores*(1-1/children)))
                trials.append(dict(selected=count,faces=candidate['faces'],controls=candidate['points'],source_error_gain=gain))
                if candidate['faces']<=MAX_FACES and candidate['points']<=MAX_POINTS and gain>best_gain:best=selected;best_gain=gain
            (root/'allocation.json').write_text(json.dumps(trials,indent=2))
            if best is None:raise ValueError('No conforming detail refinement fits the unchanged control budget')
            doc,refinement=refine(doc,best);report['refinement']=refinement
            print(json.dumps({k:v for k,v in refinement.items() if k!='parent_face'}),flush=True)
        (part/'initial-document.json').write_text(json.dumps(doc,separators=(',',':')))
        doc,fitting=fit(doc,target,part/'fit',preserve_differentials=True,anchor_source=dense,anchor_count=args.anchors)
        resolution=render_resolution(doc);basis=build_basis(doc,resolution=resolution,work_dir=part/'tessellation')
        proposal=mesh(doc,basis);proposal.export(part/'proposal.glb');(part/'document.json').write_text(json.dumps(doc,separators=(',',':')))
        docs[0]=doc;proposals=[proposal];report['components']=[dict(controls=len(doc['points']),base_quads=len(doc['faces']),fit=fitting)]
        for i in range(1,len(docs)):
            old=seed/f'part-{i}';out=root/f'part-{i}';out.mkdir();(out/'tessellation').mkdir()
            for name in ['document.json','proposal.glb','original.glb']:shutil.copyfile(old/name,out/name)
            shutil.copyfile(old/'tessellation/basis.bin',out/'tessellation/basis.bin')
            proposals.append(load_mesh((out/'proposal.glb').read_bytes()));report['components'].append({'reused_completed_component':True})
        scene=trimesh.Scene()
        for i,p in enumerate(proposals):scene.add_geometry(p,node_name=f'part-{i}',geom_name=f'part-{i}')
        scene.export(root/'proposal.glb');(root/'documents.json').write_text(json.dumps(docs,separators=(',',':')))
        report.update(status='proposal',components_preserved=len(docs),reason='Full assembly and protected-detail/visual improvement still require qualification')
    except Exception as error:
        report.update(status='failed',error=f'{type(error).__name__}: {error}');raise
    finally:
        report['seconds']=time.monotonic()-started;(root/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['components','refinement']}),flush=True)
