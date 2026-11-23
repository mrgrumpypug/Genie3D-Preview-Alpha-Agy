"""Replay fitting on a saved complete valid layout without rerunning inference."""
import argparse,json,shutil,sys,time
from pathlib import Path
import numpy as np,trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.quad_layout_v2 import read_quads
from genie3d_api.surfaces.rebuild_v2 import fit,attach_features
from genie3d_api.surfaces.subdivision import build_basis,mesh,document,render_resolution
from genie3d_api.surfaces.validity_v2 import stitch

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output',required=True);parser.add_argument('--oriented',action='store_true')
    parser.add_argument('--target-original',action='store_true',help='Diagnostic detail comparison against the unmodified source geometry')
    parser.add_argument('--preserve-differentials',action='store_true')
    parser.add_argument('--seed-documents',help='Same-topology saved documents supplying a validated fit starting point')
    args=parser.parse_args()
    source=Path(args.input).resolve();root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False);started=time.monotonic()
    if (source/'documents.json').exists():
        docs=json.loads((source/'documents.json').read_text());report=json.loads((source/'report.json').read_text())
    else:
        inventory=json.loads((source/'components.json').read_text())
        if len(inventory)!=1:raise ValueError('Partial-layout replay only supports one fully saved component')
        layout=json.loads((source/'part-0/layout/layout-report.json').read_text());v,q=read_quads(source/'part-0/layout'/layout['raw_layout'])
        doc=attach_features(document(v,q),json.loads((source/'part-0/features.json').read_text()),load_mesh((source/'part-0/target.glb').read_bytes()))
        docs=[doc];report=dict(source_components=inventory,rebuilt_components=1,components=[{'layout':layout,'source_euler':inventory[0]['euler']}])
    proposals=[];seeds=json.loads(Path(args.seed_documents).read_text()) if args.seed_documents else None
    if seeds is not None and len(seeds)!=len(docs):raise ValueError('Seed component count differs')
    shutil.copyfile(source/'original.glb',root/'original.glb')
    for i,doc in enumerate(docs):
        old=source/f'part-{i}';out=root/f'part-{i}';out.mkdir();shutil.copyfile(old/'original.glb',out/'original.glb')
        if (old/'layout/layout-report.json').exists():
            layout=json.loads((old/'layout/layout-report.json').read_text());v,q=read_quads(old/'layout'/layout['raw_layout'])
            if q.tolist()!=doc['faces']:raise ValueError('Saved layout topology changed')
            if seeds is not None:
                if seeds[i]['faces']!=doc['faces'] or seeds[i]['creases']!=doc['creases']:raise ValueError('Seed topology differs')
                doc['points']=seeds[i]['points']
            else:doc['points']=v.tolist()
            target=load_mesh((old/('original.glb' if args.target_original else 'target.glb')).read_bytes())
            doc,fit_report=fit(doc,target,out/'fit',oriented=args.oriented,preserve_differentials=args.preserve_differentials)
            resolution=render_resolution(doc);basis=build_basis(doc,resolution=resolution,work_dir=out/'tessellation')
            proposal=mesh(doc,basis);proposal.export(out/'proposal.glb');welded,_=stitch(doc,basis)
            report['components'][i].update(fit=fit_report,watertight=bool(welded.is_watertight),euler=int(welded.euler_number),oriented_volume=bool(welded.is_volume),render_triangles=len(proposal.faces),controls=len(doc['points']),base_quads=len(doc['faces']))
        else:
            shutil.copyfile(old/'proposal.glb',out/'proposal.glb');(out/'tessellation').mkdir();shutil.copyfile(old/'tessellation/basis.bin',out/'tessellation/basis.bin')
            proposal=load_mesh((out/'proposal.glb').read_bytes());report['components'][i]['reused_completed_component']=True
        docs[i]=doc;proposals.append(proposal);(out/'document.json').write_text(json.dumps(doc,separators=(',',':')))
    scene=trimesh.Scene()
    for i,p in enumerate(proposals):scene.add_geometry(p,node_name=f'part-{i}',geom_name=f'part-{i}')
    scene.export(root/'proposal.glb');report.update(accepted=False,status='proposal',refit_seconds=time.monotonic()-started,source_replay=str(source),target_original=args.target_original,preserve_differentials=args.preserve_differentials)
    (root/'documents.json').write_text(json.dumps(docs,separators=(',',':')));(root/'report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'status':'proposal','accepted':False,'components':len(docs),'seconds':report['refit_seconds']}))
