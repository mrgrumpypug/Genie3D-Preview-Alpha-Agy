"""Actual segmentation/generation/export against a separately installed API."""
import argparse
import base64
import hashlib
import json
import sys
import time
from pathlib import Path

import requests


def main():
    sys.stdout.reconfigure(errors='replace')
    parser = argparse.ArgumentParser()
    parser.add_argument('--api', required=True)
    parser.add_argument('--image', type=Path)
    parser.add_argument('--case', type=Path, required=True)
    parser.add_argument('--watch', action='store_true')
    args = parser.parse_args()
    case = args.case.resolve()
    if args.watch:
        submission = json.loads((case / 'submission.json').read_text())
    else:
        case.mkdir(parents=True, exist_ok=False)
        started = time.time()
        setup = requests.get(args.api + '/setup/status', timeout=30)
        setup.raise_for_status()
        if setup.json()['phase'] != 'ready':
            raise RuntimeError('Installed setup has not completed')
        with args.image.open('rb') as image:
            segmented = requests.post(args.api + '/segment', files={'image': (args.image.name, image)}, timeout=600)
        segmented.raise_for_status()
        subject = base64.b64decode(segmented.json()['rgba_b64'], validate=True)
        (case / 'installed-subject.png').write_bytes(subject)
        print('Installed BiRefNet segmentation completed', flush=True)
        response = requests.post(args.api + '/generate', files={'image': ('subject.png', subject, 'image/png')},
            data=dict(steps=40, guidance=6, octree_res=256, model_version='2.1', generate_texture='false',
                      mesh_upscale='false', bas_relief='false', auto_displacement='false'), timeout=120)
        response.raise_for_status()
        submission = dict(**response.json(), started=started)
        (case / 'submission.json').write_text(json.dumps(submission, indent=2))
        print(json.dumps(submission), flush=True)
    with requests.get(args.api + '/status/' + submission['job_id'], stream=True, timeout=(15, 180)) as stream:
        stream.raise_for_status()
        with (case / 'events.jsonl').open('a', encoding='utf-8') as events:
            for line in stream.iter_lines():
                if not line.startswith(b'data: '):
                    continue
                event = json.loads(line[6:])
                events.write(json.dumps(event) + '\n')
                events.flush()
                if event.get('log') and 'it/s]' not in event['log'] and 's/it]' not in event['log']:
                    print(event['log'], flush=True)
                if not event.get('done'):
                    continue
                if event.get('error'):
                    raise RuntimeError(event['error'])
                response = requests.post(args.api + '/export', data=dict(job_id=submission['job_id'],
                    format='glb', units='m', repair='false', auto_level='false'), timeout=120)
                response.raise_for_status()
                output = case / 'installed-generation.glb'
                with output.open('xb') as writer:
                    writer.write(response.content)
                import numpy as np
                import trimesh
                mesh = trimesh.load(output, force='mesh', process=False)
                assert len(mesh.faces) and np.isfinite(mesh.vertices).all()
                report = dict(status='pass', seconds=time.time() - submission['started'],
                    vertices=len(mesh.vertices), faces=len(mesh.faces), bytes=output.stat().st_size,
                    sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                    scope='Installed API: BiRefNet -> Hunyuan2.1 40/256 -> export endpoint -> GLB reopen',
                    runtime_data=setup.json().get('dataDirectory') if not args.watch else None)
                (case / 'report.json').write_text(json.dumps(report, indent=2))
                print(json.dumps(report), flush=True)
                return
    raise RuntimeError('Status disconnected; use --watch with the saved case identity.')


if __name__ == '__main__':
    main()
