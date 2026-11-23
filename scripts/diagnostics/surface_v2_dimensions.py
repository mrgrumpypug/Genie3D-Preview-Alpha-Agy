"""Independent known-truth dimension checks; no regeneration or gate relaxation."""
import argparse,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--runs',nargs='+',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    root=Path(args.output);root.mkdir(parents=True,exist_ok=False);cases=[]
    for run in args.runs:
        mesh=load_mesh((Path(run)/'mechanical/proposal.glb').read_bytes());v=mesh.vertices
        radial=np.linalg.norm(v[:,:2],axis=1);middle=(v[:,2]>.2)&(v[:,2]<1)&(radial>.4)&(radial<.5)
        if not middle.any():raise ValueError('Missing labelled boss surface')
        case=dict(run=str(run),known_boss_radius=.45,known_height=1.2,
            boss_radius_median_relative_error=float(abs(np.median(radial[middle])/.45-1)),
            boss_radius_p95_relative_error=float(np.quantile(abs(radial[middle]-.45),.95)/.45),
            overall_height_relative_error=float(abs(mesh.extents[2]/1.2-1)),
            measurement='Known labelled boss band; full rendered-surface height, not fitted-parameter-only accuracy')
        case['passed']=bool(case['boss_radius_p95_relative_error']<=.01 and case['overall_height_relative_error']<=.01);cases.append(case)
    report=dict(status='passed' if all(c['passed'] for c in cases) else 'failed',cases=cases,tolerance=.01)
    (root/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
    if report['status']!='passed':raise SystemExit(1)
