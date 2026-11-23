"""Replay immutable saved image-generated models, never fresh GPU inference."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.rebuild_v2 import rebuild_components

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--output',required=True)
    parser.add_argument('--cases',nargs='+',default=['car','panda']);parser.add_argument('--quads',type=int,default=4000)
    parser.add_argument('--trace-cache',help='Diagnostic only: reuse exact-input completed field/trace artifacts')
    parser.add_argument('--field-cache',help='Diagnostic only: transport solved directions to exact unchanged source; skip geometry cleanup')
    parser.add_argument('--preserve-topology',action='store_true',help='Compute and import directions while preserving the original target geometry')
    parser.add_argument('--guide-root',help='Diagnostic: constrain existing edges around a small previous trace failure')
    parser.add_argument('--preserve-detail',action='store_true',help='Experimental: retain unsupported freeform evidence and fit differential shape')
    args=parser.parse_args();root=Path(args.output).resolve();root.mkdir(parents=True,exist_ok=False)
    results=[]
    for name in args.cases:
        original=Path(args.input)/name/'surface/original.glb';data=original.read_bytes();digest=hashlib.sha256(data).hexdigest();started=time.monotonic()
        try:
            docs,proposals,report=rebuild_components(load_mesh(data),root/name,target_quads=args.quads,seed=20261107,
                trace_cache=Path(args.trace_cache)/name if args.trace_cache else None,
                field_cache=Path(args.field_cache)/name if args.field_cache else None,preserve_topology=args.preserve_topology,
                guide_root=Path(args.guide_root)/name if args.guide_root else None,detail_preserve=args.preserve_detail)
            result=dict(case=name,status='proposal',accepted=False,report=report)
        except Exception as error:
            result=dict(case=name,status='failed',accepted=False,error=f'{type(error).__name__}: {error}')
        result.update(seconds=time.monotonic()-started,original_sha256=digest,original_unchanged=hashlib.sha256(original.read_bytes()).hexdigest()==digest)
        results.append(result);(root/'report.json').write_text(json.dumps(results,indent=2));print(json.dumps(result),flush=True)
    if not all(r['status']=='proposal' and r['original_unchanged'] for r in results):raise SystemExit(1)
