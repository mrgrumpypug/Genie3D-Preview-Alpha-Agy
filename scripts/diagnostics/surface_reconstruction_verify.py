"""Exercise real source -> native fitting -> editable GLB without model inference."""
from pathlib import Path
import argparse
import json
import time
import trimesh
from genie3d_api.surfaces.reconstruction import rebuild
from genie3d_api.surfaces.document import load_mesh,tessellate,METADATA_KEY,apply_edit

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',required=True)
    parser.add_argument('--input')
    parser.add_argument('--shape',choices=['sphere','cylinder','organic','box','torus'],default='organic')
    parser.add_argument('--detail',type=float,default=.75)
    args=parser.parse_args()
    root=Path(args.output);root.mkdir(parents=True,exist_ok=False)
    if args.input:
        source=Path(args.input)
    else:
        mesh=trimesh.creation.cylinder(radius=.5,height=2,sections=128) if args.shape=='cylinder' else trimesh.creation.icosphere(subdivisions=3)
        if args.shape=='box':mesh=trimesh.creation.box(extents=[2.,1.,.6])
        if args.shape=='torus':mesh=trimesh.creation.torus(major_radius=1.,minor_radius=.3,major_sections=96,minor_sections=32)
        if args.shape=='organic':mesh.apply_scale([1.,.65,.45])
        source=root/'original.glb';mesh.export(source)
    started=time.perf_counter()
    report=rebuild(str(source),str(root/'fit'),{'version':1,'strength':.3,'detail':args.detail},log=lambda s:print(s,flush=True))
    loaded=load_mesh((root/'fit/proposal.glb').read_bytes())
    doc=loaded.metadata[METADATA_KEY]
    reevaluated=tessellate(doc,12 if doc['features'] else 6)
    assert len(reevaluated.faces)==len(loaded.faces)
    pinned=apply_edit(doc,{'kind':'pin','ids':[0]},doc['revision'])
    assert pinned['pins']==[0]
    report['roundtrip_controls']=True
    report['total_seconds']=time.perf_counter()-started
    (root/'report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report),flush=True)
    if not report['accepted']:raise SystemExit(1)
