"""One cached regional join; immutable output and no inference."""
import os
os.environ['OPENBLAS_NUM_THREADS']='2'
from pathlib import Path
import argparse
import json
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.fusion_buffers import DiskMeshes
from genie3d_api.fusion_evidence import EvidenceBundle,evaluate_mesh,refinement_accepted
from genie3d_api.fusion_geometry import upright_transform
from genie3d_api.fusion_patch_join import propose_regional_join
from genie3d_api.error_formatter import ReconstructionResourceError
from scripts.diagnostics.fusion_reference_recover import render_comparison


def run(source,output,preferred_source_id):
    output.mkdir(parents=True,exist_ok=False)
    state=json.loads((source/'state.json').read_text(encoding='utf-8'))
    order=state.get('regional_candidate_order')
    if not order: raise ValueError('Saved cached-aligned buffer order is unavailable')
    by_path={p['path']:p for p in state['priors']}
    priors=[by_path[name] for name in order]
    evidence=EvidenceBundle.load(source/'evidence.npz')
    ranked=sorted(range(len(priors)),key=lambda i:priors[i]['source_id']!=preferred_source_id)
    meshes=DiskMeshes([source/f'cached-aligned-{i}.npz' for i in ranked])
    indices=[evidence.source_ids.index(priors[i]['source_id']) for i in ranked]
    try:
        result,report=propose_regional_join(meshes,indices,evidence,output)
    except ReconstructionResourceError as error:
        (output/'report.json').write_text(json.dumps(dict(status='resource_blocked',accepted=False,reason=str(error)),indent=2))
        raise
    reference=meshes[0]
    before=evaluate_mesh(reference,evidence,resolution=128)
    after=evaluate_mesh(result,evidence,resolution=128)
    report.update(baseline_quality=before,quality=after,per_view_gate_passed=refinement_accepted(before,after),
                  visual_review='pending',cached_only=True)
    (output/'report.json').write_text(json.dumps(report,indent=2))
    transform=upright_transform(evidence,reference)
    reference.apply_transform(transform)
    result.apply_transform(transform)
    reference.export(output/'reference.glb')
    result.export(output/'proposal.glb')
    render_comparison([reference,result],['preserved reference','regional proposal'],output/'comparison.png')
    print(json.dumps({k:report[k] for k in ('accepted','contributors','attempts','per_view_gate_passed')}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--preferred-source-id',required=True)
    args=parser.parse_args()
    run(args.source,args.output,args.preferred_source_id)
