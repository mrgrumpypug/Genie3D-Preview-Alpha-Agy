"""Known-truth shape/noise proof for regional primitives and quadratic recovery."""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.features_v2 import recover_target


def boss():
    # One connected closed part: flange, annular plane, cylindrical boss and cap.
    profile=[]
    for r in np.linspace(0,.8,9):profile.append((r,-.1))
    for z in np.linspace(-.1,.1,5)[1:]:profile.append((.8,z))
    for r in np.linspace(.8,.45,6)[1:]:profile.append((r,.1))
    for z in np.linspace(.1,1.1,17)[1:]:profile.append((.45,z))
    for r in np.linspace(.45,0,7)[1:]:profile.append((r,1.1))
    points=[];rings=[];n=64
    for radius,z in profile:
        if radius==0:rings.append([len(points)]*n);points.append([0,0,z])
        else:
            ring=[]
            for angle in np.linspace(0,2*np.pi,n,endpoint=False):ring.append(len(points));points.append([radius*np.cos(angle),radius*np.sin(angle),z])
            rings.append(ring)
    faces=[]
    for a,b in zip(rings,rings[1:]):
        for j in range(n):
            k=(j+1)%n
            for triangle in [(a[j],b[j],b[k]),(a[j],b[k],a[k])]:
                if len(set(triangle))==3:faces.append(triangle)
    mesh=trimesh.Trimesh(points,faces,process=False);mesh.fix_normals();assert mesh.is_volume
    return mesh


def organic():
    mesh=trimesh.creation.icosphere(subdivisions=4)
    p=mesh.vertices.copy();p*=1+.10*np.sin(p[:,0,None]*3)*np.sin(p[:,1,None]*2)
    mesh.vertices=p*np.array([.75,1.1,.65]);return mesh


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--seed',type=int,default=20261107);args=parser.parse_args()
    root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False);report=dict(status='running',cases=[])
    try:
        for name,create in [('mechanical',boss),('organic',organic)]:
            folder=root/name;folder.mkdir();clean=create();source=clean.copy();extent=float(max(clean.extents));seed=args.seed
            rng=np.random.default_rng(seed);noise=rng.normal(0,extent*.006,(len(source.vertices),1))*source.vertex_normals
            source.vertices+=noise;clean.export(folder/'clean.glb');source.export(folder/'noisy.glb')
            started=time.perf_counter();result,fit=recover_target(source,seed=seed)
            result.export(folder/'regularized.glb');(folder/'features.json').write_text(json.dumps(fit,indent=2))
            # Equal vertex correspondences are known by construction; no nearest-point
            # scoring against the noisy input can earn a false denoising pass.
            before=float(np.sqrt(np.mean(np.sum((source.vertices-clean.vertices)**2,axis=1))))
            after=float(np.sqrt(np.mean(np.sum((result.vertices-clean.vertices)**2,axis=1))))
            improvement=1-after/before
            features=[{k:v for k,v in f.items() if k!='support'} for f in fit['features']]
            case=dict(case=name,vertices=len(source.vertices),triangles=len(source.faces),noise_seed=seed,
                before_known_truth_rms=before,after_known_truth_rms=after,noise_reduction_percent=improvement*100,
                features=features,curves=fit['curves'],seconds=time.perf_counter()-started,
                topology_unchanged=bool(np.array_equal(source.faces,result.faces)),
                watertight=bool(result.is_watertight),positive_volume=bool(result.is_volume))
            if name=='mechanical':
                cylinders=[f for f in features if f['kind']=='cylinder'];case['boss_radius_relative_error']=min((abs(f['radius']/.45-1) for f in cylinders),default=None)
            case['passed']=bool(improvement>=.5 and case['watertight'] and case['positive_volume'] and
                (name!='mechanical' or case['boss_radius_relative_error'] is not None and case['boss_radius_relative_error']<=.01))
            report['cases'].append(case);(folder/'report.json').write_text(json.dumps(case,indent=2));print(json.dumps(case),flush=True)
        report['status']='passed' if all(c['passed'] for c in report['cases']) else 'failed'
    finally:(root/'report.json').write_text(json.dumps(report,indent=2))
    if report['status']!='passed':raise SystemExit(1)
