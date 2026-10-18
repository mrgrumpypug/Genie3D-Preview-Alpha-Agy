"""Actual cached candidate-only HTTP/SSE/export check; no inference or UI activation."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time
import requests


def run(identity,source_id,output):
    output.mkdir(parents=True,exist_ok=False)
    api='http://127.0.0.1:8765'
    response=requests.get(api+'/health',timeout=3)
    response.raise_for_status()
    if response.json().get('lifecycle_state')!='IDLE': raise RuntimeError('API is busy')
    response=requests.post(f'{api}/reconstruction/{identity}/fuse',
        data=dict(preferred_source_id=source_id,action='use_candidate',generate_texture='false'),
        headers={'Origin':'http://localhost:1420'},timeout=10)
    response.raise_for_status()
    submitted=response.json()
    job_id=submitted['job_id']
    (output/'submitted.json').write_text(json.dumps(submitted,indent=2))
    print('Submitted cached candidate-only job',job_id,flush=True)
    try:
        finished=None
        deadline=time.monotonic()+60
        with requests.get(f'{api}/status/{job_id}',stream=True,timeout=(5,55)) as stream:
            stream.raise_for_status()
            for line in stream.iter_lines():
                if time.monotonic()>deadline: raise TimeoutError('Cached export exceeded 60 seconds')
                if not line.startswith(b'data: '): continue
                event=json.loads(line[6:])
                if event.get('done'):
                    finished=event
                    break
        if finished is None or finished.get('error'): raise RuntimeError(str((finished or {}).get('error') or 'Missing completion'))
        response=requests.get(f'{api}/reconstruction/{job_id}',timeout=5)
        response.raise_for_status()
        state=response.json()
        if state['regional_fusion']['decision']!='candidate_only': raise RuntimeError('Candidate-only action was not honored')
        response=requests.get(f'{api}/reconstruction/{job_id}/asset/result.glb',timeout=10)
        response.raise_for_status()
        (output/'result.glb').write_bytes(response.content)
        report=dict(job_id=job_id,decision=state['regional_fusion']['decision'],status=state['status'],
            bytes=len(response.content),sha256=hashlib.sha256(response.content).hexdigest(),
            http_asset_status=response.status_code,parent_reconstruction_id=state.get('parent_reconstruction_id'),
            source_id=source_id,candidate_only=True,inference=False,ui_activation=False)
        (output/'report.json').write_text(json.dumps(report,indent=2))
        print(json.dumps(report),flush=True)
        return job_id
    except BaseException:
        requests.post(f'{api}/jobs/{job_id}/cancel',timeout=5)
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--identity',required=True)
    parser.add_argument('--source-id',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    run(args.identity,args.source_id,args.output)
