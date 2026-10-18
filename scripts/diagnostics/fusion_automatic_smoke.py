"""Immutable automatic cached reconstruction; all source identities are equal."""
import os
os.environ['OPENBLAS_NUM_THREADS']='2'
from pathlib import Path
import argparse
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.fusion_buffers import DiskMeshes
from genie3d_api.fusion_evidence import EvidenceBundle, evaluate_mesh
from genie3d_api.fusion_automatic import assemble_automatic
from genie3d_api.error_formatter import ReconstructionResourceError, ReconstructionQualityError
from scripts.diagnostics.fusion_reference_recover import render_comparison


def run(source,output,resolution):
    output.mkdir(parents=True,exist_ok=False)
    state=json.loads((source/'state.json').read_text(encoding='utf-8'))
    order=state.get('regional_candidate_order')
    if not order:raise ValueError('Saved aligned buffer order is unavailable')
    by_path={p['path']:p for p in state['priors']}
    evidence=EvidenceBundle.load(source/'evidence.npz')
    indices=[evidence.source_ids.index(by_path[name]['source_id']) for name in order]
    meshes=DiskMeshes([source/f'cached-aligned-{i}.npz' for i in range(len(order))])
    try:
        result,report=assemble_automatic(meshes,indices,evidence,output,resolution,log=lambda m:print(m,flush=True))
        report['quality']=evaluate_mesh(result,evidence,resolution=128)
        report.update(cached_only=True,status='geometry_accepted' if report['accepted'] else 'quality_rejected',
                      live_promoted=False)
        # Shared raw-world frame, without selecting a privileged prior transform.
        render_comparison([result],['automatic / raw photographic frame'],output/'comparison.png')
    except (ReconstructionResourceError,ReconstructionQualityError,RuntimeError) as error:
        status='resource_blocked' if isinstance(error,ReconstructionResourceError) else 'quality_rejected' if isinstance(error,ReconstructionQualityError) else 'worker_failed'
        report=dict(status=status,accepted=False,reason=str(error),live_promoted=False)
        (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps(report),flush=True)
        raise
    (output/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:report.get(k) for k in
        ('status','accepted','contributors','components','per_view_gate_passed','rejection_reasons')}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--resolution',type=int,default=384)
    args=parser.parse_args()
    run(args.source,args.output,args.resolution)
