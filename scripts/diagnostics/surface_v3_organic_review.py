"""Render frozen organic source/candidate views and control-only error plots."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.materials.observations import MaterialCamera,render_preview,render_buffers
from scripts.diagnostics.surface_v3_organic_verify import load_fixture,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fixture',type=Path,required=True);parser.add_argument('--run',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    source,_,_,_,profile,manifest=load_fixture(args.fixture)
    raw=(args.run/'report.json').read_bytes();report=json.loads(raw)
    if report['status']!='completed-organic-experiment' or report['fixture_sha256']!=sha(args.fixture/'fixture.json'):raise ValueError('Completed matching frozen fixture/run required')
    args.output.mkdir(parents=True,exist_ok=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import Normalize
    with np.load(args.fixture/'cohorts.npz',allow_pickle=False) as cohorts:core=cohorts['core'];collar=cohorts['collar']
    views=json.loads((args.fixture/'views.json').read_text());cameras={key:MaterialCamera.from_dict(value) for key,value in views.items()}
    summary=dict(scope='Matched frozen cameras and vertex cohorts. Annotation-assisted controls, not real-figurine ground truth.',run_sha256=hashlib.sha256(raw).hexdigest(),cases=[])
    for case in report['cases']:
        name=case['name']
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}',name):raise ValueError('Unsafe case label')
        folder=args.run/name;candidate=load_mesh((folder/'candidate.glb').read_bytes());incoming=load_mesh((folder/'input.glb').read_bytes())
        if not np.array_equal(candidate.faces,source.faces):raise ValueError('Unexpected reordered source faces')
        summary['cases'].append(dict(name=name,choice=case['choice'],frozen_core_reduction=case['body_correspondence_errors']['frozen_core']['reduction'],
            core=case['frozen_core'],collar=case['frozen_collar'],contact_frozen_vertices=len(case['proposal'].get('contact_frozen_vertices',[])),
            detail_responses={key:value['source_aligned_relief_response'] for key,value in case['detail_retention'].items()},candidate_sha256=sha(folder/'candidate.glb')))
        if name=='original':
            fig,axes=plt.subplots(2,len(cameras),figsize=(13,9))
            for col,(label,camera) in enumerate(cameras.items()):
                for row,(mesh,title) in enumerate(((source,'Original generated mesh'),(candidate,'Unapproved body proposal'))):
                    axes[row,col].imshow(render_preview(mesh,camera));axes[row,col].set_title(title+' / '+label);axes[row,col].axis('off')
            fig.suptitle('Frozen cameras; full original geometry; protected face/hat/limbs retained. Original quality remains unproven.')
            fig.tight_layout();fig.savefig(args.output/'matched-original.png',dpi=140);plt.close(fig)
            movement=np.linalg.norm(candidate.vertices-source.vertices,axis=1);_,ids,_=render_buffers(source,cameras['reference'])
            image=np.full((*ids.shape,4),[.96,.96,.96,1.]);valid=ids>=0
            norm=Normalize(0,max(float(movement.max()),1e-12));cmap=plt.get_cmap('viridis')
            image[valid]=cmap(norm(movement[source.faces[ids[valid]]].mean(axis=1)))
            fig,axis=plt.subplots(figsize=(6,6));axis.imshow(image);axis.axis('off');axis.set_title('Original body proposal: displacement\nFixed source geometry is zero')
            fig.colorbar(plt.cm.ScalarMappable(norm=norm,cmap=cmap),ax=axis,shrink=.7,label='Model units, face mean');fig.tight_layout();fig.savefig(args.output/'original-displacement.png',dpi=140);plt.close(fig)
        if name=='control-43':
            camera=cameras['reference'];fig,axes=plt.subplots(1,3,figsize=(13,5))
            for axis,mesh,title in zip(axes,[source,incoming,candidate],['Frozen generated-mesh reference','Known added-noise input','Body candidate']):
                axis.imshow(render_preview(mesh,camera));axis.set_title(title);axis.axis('off')
            fig.suptitle('Noise control only; reference is not ground truth for the photographed figurine');fig.tight_layout();fig.savefig(args.output/'control-43-models.png',dpi=145);plt.close(fig)
            with np.load(folder/'input.npz',allow_pickle=False) as data:p=data['vertices']
            e0=np.linalg.norm(p[core]-source.vertices[core],axis=1);e1=np.linalg.norm(candidate.vertices[core]-source.vertices[core],axis=1)
            bins=np.linspace(0,max(float(e0.max()),float(e1.max())),50)
            fig,axis=plt.subplots(figsize=(8,4));axis.hist(e0,bins=bins,alpha=.6,label='Added-noise input');axis.hist(e1,bins=bins,alpha=.6,label='Candidate')
            axis.set(xlabel='Error to frozen generated-mesh reference (model units)',ylabel='Source vertex count',title='Same frozen 6,418 core IDs; rolled-back/pinned vertices included');axis.legend()
            fig.tight_layout();fig.savefig(args.output/'control-43-errors.png',dpi=145);plt.close(fig)
    summary['review_code_sha256']=sha(Path(__file__))
    (args.output/'review.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(dict(cases=len(summary['cases']),output=str(args.output))))


if __name__=='__main__':main()
