"""Hash-verified cached join replay with individual failure artifacts, no inference."""
import os
os.environ['OPENBLAS_NUM_THREADS']='2'
from pathlib import Path
import argparse
import hashlib
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.isolated_worker import run_isolated
from genie3d_api.error_formatter import ReconstructionResourceError,ReconstructionQualityError


def run(source,output,diagnostic_trace=False):
    source=source.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=False)
    inputs=json.loads((source/'automatic-spec.json').read_text())
    names=inputs['surfaces']+[inputs['evidence'],'automatic-spec.json','automatic-report.json',
                              'coherent-scaffold.glb','coherent-ownership.npz']
    if any(Path(name).name!=name for name in names):raise ValueError('Invalid input basename')
    for name in inputs['surfaces']:
        visual=Path(name).with_suffix('.visual.glb').name
        if (source/visual).is_file():names.append(visual)
    hashes={name:hashlib.sha256((source/name).read_bytes()).hexdigest() for name in names}
    spec=output/'replay-spec.json'
    spec.write_text(json.dumps(dict(input_directory=str(source),input_sha256=hashes,diagnostic_trace=diagnostic_trace),indent=2),encoding='utf-8')
    try:
        report=run_isolated('genie3d_api.fusion_automatic:rejoin_from_spec',args=[str(spec)],
            work_dir=output,timeout_s=600,log=lambda m:print(m,flush=True))
    except (ReconstructionResourceError,ReconstructionQualityError,RuntimeError) as error:
        status='resource_blocked' if isinstance(error,ReconstructionResourceError) else 'replay_failed'
        report=dict(status=status,accepted=False,live_promoted=False,reason=str(error),
            captured_failures=len(list(output.glob('join-*.npz'))),input_sha256=hashes)
        (output/'failure-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        raise
    print(json.dumps({k:report[k] for k in ('status','contributors','components','per_view_gate_passed')}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--trace',action='store_true',help='Capture local delayed stacks for slow joins')
    args=parser.parse_args();run(args.source,args.output,args.trace)
