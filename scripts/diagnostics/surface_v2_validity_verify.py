"""Audit complete stored-proposal tessellations in disposable native workers."""
import argparse,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.subdivision import build_basis
from genie3d_api.surfaces.validity_v2 import audit

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--runs',nargs='+',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    root=Path(args.output);root.mkdir(parents=True,exist_ok=False);cases=[]
    try:
        for run in args.runs:
            for name in ('mechanical','organic'):
                folder=Path(run)/name;doc=json.loads((folder/'document.json').read_text());original=json.loads((folder/'report.json').read_text())
                resolution=round(np.sqrt(original['render_triangles']/(2*len(doc['faces']))))
                key=Path(run).name+'-'+name
                basis=build_basis(doc,resolution=resolution,work_dir=root/(key+'-basis'))
                result=audit(doc,basis,root/key);result.update(run=str(run),case=name,resolution=resolution)
                cases.append(result);print(json.dumps({k:v for k,v in result.items() if k not in ('self_intersecting_faces','shared_edge_foldover_pairs','coplanar_overlap_pairs')}),flush=True)
    finally:
        report=dict(status='passed' if len(cases)==len(args.runs)*2 and all(c['no_detected_defects'] for c in cases) else 'failed',cases=cases)
        (root/'report.json').write_text(json.dumps(report,indent=2))
    if report['status']!='passed':raise SystemExit(1)
