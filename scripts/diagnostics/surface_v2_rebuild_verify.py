"""Whole geometric reconstruction proof on known-truth noisy objects."""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.rebuild_v2 import rebuild


def distance(source,target,points):
    values=[]
    for start in range(0,len(points),128):
        _,d,_=trimesh.proximity.closest_point(target,points[start:start+128]);values.extend(d)
    return np.asarray(values)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output',required=True)
    parser.add_argument('--preserve-detail',action='store_true')
    args=parser.parse_args();root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    report={'status':'running','cases':[]}
    try:
        for name in ('mechanical','organic'):
            folder=Path(args.input)/name;source=load_mesh((folder/'noisy.glb').read_bytes());truth=load_mesh((folder/'clean.glb').read_bytes())
            started=time.perf_counter();doc,basis,result,reconstruction=rebuild(source,root/name,target_quads=800,seed=20261107,detail_preserve=args.preserve_detail)
            points,_=trimesh.sample.sample_surface(truth,4096,seed=20261107)
            before=distance(truth,source,points);after=distance(truth,result,points)
            rms_before=float(np.sqrt(np.mean(before**2)));rms_after=float(np.sqrt(np.mean(after**2)))
            reverse_points,_=trimesh.sample.sample_surface(result,4096,seed=20261107)
            reverse=distance(result,truth,reverse_points)
            case=dict(case=name,seconds=time.perf_counter()-started,controls=len(doc['points']),base_quads=len(doc['faces']),
                known_truth_surface_rms_before=rms_before,known_truth_surface_rms_after=rms_after,
                known_truth_noise_reduction_percent=(1-rms_after/rms_before)*100,
                known_truth_reverse_p95=float(np.quantile(reverse,.95)),reconstruction=reconstruction)
            case['passed']=bool(case['known_truth_noise_reduction_percent']>=50 and reconstruction['watertight'] and
                                reconstruction['oriented_volume'] and reconstruction['euler']==int(truth.euler_number))
            report['cases'].append(case);print(json.dumps(case),flush=True)
        report['status']='passed' if all(c['passed'] for c in report['cases']) else 'failed'
    except Exception as error:report.update(status='failed',error=str(error));raise
    finally:(root/'qualification.json').write_text(json.dumps(report,indent=2))
    if report['status']!='passed':raise SystemExit(1)
