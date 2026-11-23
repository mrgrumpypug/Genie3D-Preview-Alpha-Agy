"""Read-only Stage3 artifact comparison; writes only to a fresh review folder."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import numpy as np
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh


def errors(mesh,points):
    values=[]
    for start in range(0,len(points),128):
        _,distance,_=trimesh.proximity.closest_point(mesh,points[start:start+128]);values.extend(distance)
    d=np.asarray(values)
    return dict(samples=len(d),rms=float(np.sqrt(np.mean(d*d))),p95=float(np.quantile(d,.95)),maximum=float(d.max()))


def sample(points,ids,maximum):
    ids=np.asarray(ids,dtype=int)
    if len(ids)>maximum:ids=ids[np.linspace(0,len(ids)-1,maximum,dtype=int)]
    return points[ids]


def preview(source,candidate,path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import Normalize
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    p=np.asarray(source.vertices);faces=np.asarray(source.faces);q=np.asarray(candidate.vertices)
    if not np.array_equal(faces,candidate.faces):raise ValueError('Preview requires exact source connectivity')
    movement=np.linalg.norm(q-p,axis=1);lo,hi=source.bounds;center=(lo+hi)/2;radius=float(max(hi-lo))*.55
    fig=plt.figure(figsize=(17,6));light=np.asarray([.4,-.6,.7]);light/=np.linalg.norm(light)
    normalizer=Normalize(vmin=0,vmax=max(float(movement.max()),1e-12));color_map=plt.get_cmap('viridis')
    for i,(points,title) in enumerate(((p,'Original'),(q,'Qualified local candidate'),(p,'Displacement on original triangles'))):
        axis=fig.add_subplot(1,3,i+1,projection='3d');tri=points[faces]
        normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-30)
        color=np.tile([.7,.73,.75,1.],(len(faces),1))
        if i==2:color=color_map(normalizer(movement[faces].mean(axis=1)))
        else:color[:,:3]*=(.45+.55*np.abs(normals@light))[:,None]
        axis.add_collection3d(Poly3DCollection(tri,facecolors=color,edgecolor='none'))
        axis.set(xlim=(center[0]-radius,center[0]+radius),ylim=(center[1]-radius,center[1]+radius),zlim=(center[2]-radius,center[2]+radius),xlabel='Source X',ylabel='Source Y',zlabel='Source Z',title=title)
        axis.set_box_aspect((1,1,1));axis.view_init(elev=22,azim=35)
    scalar=plt.cm.ScalarMappable(norm=normalizer,cmap=color_map)
    fig.colorbar(scalar,ax=fig.axes[-1],shrink=.45,pad=.12,label='Vertex motion (model units; face mean)')
    fig.suptitle('Dense low-noise control — all original triangles, matched camera and scale; no production promotion')
    fig.subplots_adjust(left=.01,right=.96,bottom=.04,top=.89,wspace=.12);fig.savefig(path,dpi=145);plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    run=Path(args.run).resolve();raw=(run/'report.json').read_bytes();report=json.loads(raw)
    if report['status']!='completed-local-experiment':raise ValueError('Completed Stage3 run required')
    root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    result=dict(scope='Identical evaluation-only source vertex samples per region; closest triangle distance for every arm. Correlated finite samples, not whole-surface certification.',
                run_report_sha256=hashlib.sha256(raw).hexdigest(),cases=[])
    for case in report['cases']:
        name=case['name']
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,80}',name):raise ValueError('Unsafe case label')
        if case['transform'] is not None:continue # Comparisons were preregistered on development families.
        folder=run/name
        with np.load(folder/'evaluation-only-truth.npz',allow_pickle=False) as data:truth=data['vertices']
        receipt=json.loads((folder/'candidate-receipt.json').read_text())
        outside=np.setdiff1d(np.arange(len(truth)),receipt['moved_vertices'])
        radial=np.linalg.norm(truth[:,:2],axis=1);attachment=np.flatnonzero((abs(truth[:,2]-.1)<.05)&(abs(radial-.45)<.06))
        domains=dict(core=sample(truth,receipt['core_vertices'],1024),collar=sample(truth,receipt['collar_vertices'],1024),
                     attachment=sample(truth,attachment,1024),exterior=sample(truth,outside,2048),whole_source=sample(truth,np.arange(len(truth)),4096))
        arms={'original':folder/'original.glb','recover_target':folder/'legacy-recover-target.glb','local_candidate':folder/'candidate.glb',
              'v2_full_rebuild':folder/'legacy-full-rebuild/rebuild/proposal.glb'}
        compared={};original=load_mesh((folder/'original.glb').read_bytes())
        for label,path in arms.items():
            if not path.exists():
                compared[label]=dict(status='no_completed_mesh',score=None);continue
            mesh=load_mesh(path.read_bytes())
            same=bool(np.array_equal(mesh.faces,original.faces) and len(mesh.vertices)==len(original.vertices))
            compared[label]=dict(status='measured_proposal',production_approved=False,ordered_connectivity_equal=same,
                exact_exterior_float32_equal=bool(np.array_equal(mesh.vertices[outside],original.vertices[outside])) if same else None,
                regions={key:errors(mesh,points) for key,points in domains.items() if len(points)},mesh_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        result['cases'].append(dict(name=name,local_proof_decision=case['decision'],full_rebuild_outcome=case.get('v2_full_rebuild'),arms=compared))
        if case['decision']=='correct' and not (root/'matched-models.png').exists():
            preview(original,load_mesh((folder/'candidate.glb').read_bytes()),root/'matched-models.png')
    result['review_code_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (root/'comparison.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(dict(cases=len(result['cases']),output=str(root))))


if __name__=='__main__':main()
