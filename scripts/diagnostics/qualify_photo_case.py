"""Exercise the running desktop API without selecting a candidate or replacing data.

Use --prepare first to inspect masks, then --generate to submit the reviewed case.
All photos and generated artifacts stay in the ignored local verification directory.
"""
import argparse
import base64
import contextlib
import hashlib
import json
import shutil
import sys
from pathlib import Path

import requests
from PIL import Image, ImageDraw


def write_json(path, value):
    with path.open('x', encoding='utf-8') as writer:
        json.dump(value, writer, indent=2)


def main():
    sys.stdout.reconfigure(errors='replace')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', type=Path)
    parser.add_argument('--api', default='http://127.0.0.1:8765')
    parser.add_argument('--previous-project', type=Path, help='Import a completed project and exercise its compatible cached reconstruction.')
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--prepare', action='store_true')
    action.add_argument('--generate', action='store_true')
    action.add_argument('--watch', action='store_true', help='Reconnect to this case\'s existing job; never resubmit.')
    args = parser.parse_args()
    case = args.case.resolve(strict=True)
    photos = [case / f'listing-{i:02}.jpg' for i in range(8)]
    masks = [case / f'subject-{i:02}.png' for i in range(8)]
    health = requests.get(args.api + '/health', timeout=15)
    health.raise_for_status()
    if not args.watch and health.json().get('lifecycle_state') != 'IDLE':
        raise RuntimeError('Desktop is not idle; leave its active operation alone.')
    if args.prepare:
        if any(path.exists() for path in masks):
            raise FileExistsError('Masks already exist; use a fresh case for another preparation.')
        for photo, mask in zip(photos, masks):
            with photo.open('rb') as reader:
                response = requests.post(args.api + '/segment',
                    files={'image': (photo.name, reader, 'image/jpeg')}, timeout=600)
            response.raise_for_status()
            with mask.open('xb') as writer:
                writer.write(base64.b64decode(response.json()['rgba_b64'], validate=True))
            with Image.open(mask) as subject, Image.open(photo) as original:
                if subject.size != original.size or subject.mode != 'RGBA':
                    raise RuntimeError('Subject mask lost alignment or alpha.')
            print(f'Prepared {mask.name}', flush=True)
        sheet = Image.new('RGB', (1000, 500), '#303030')
        draw = ImageDraw.Draw(sheet)
        for i, mask in enumerate(masks):
            with Image.open(mask) as subject:
                subject.thumbnail((246, 218))
                x, y = (i % 4) * 250, (i // 4) * 250
                sheet.paste(subject, (x, y + 25), subject)
                draw.text((x + 4, y + 5), mask.name, fill='white')
        sheet.save(case / 'subject-contact-sheet.jpg')
        return

    if args.watch:
        submission = json.loads((case / 'submission.json').read_text())
    else:
        submission = submit(args, case, photos, masks)
    watch(args.api, case, submission)


def submit(args, case, photos, masks):
    if (case / 'submission.json').exists():
        raise FileExistsError('Case already submitted. Inspect its saved job instead of duplicating it.')
    with contextlib.ExitStack() as stack:
        files = [('images', (mask.name, stack.enter_context(mask.open('rb')), 'image/png'))
                 for mask in masks]
        files += [('source_images', (photo.name, stack.enter_context(photo.open('rb')), 'image/jpeg'))
                  for photo in photos]
        settings = dict(input_kind='photos', model_id='genie-fusion', fusion25='true',
                        steps=40, octree_res=256, guidance=6.0, seed=0,
                        mesh_upscale='false', generate_texture='false')
        if args.previous_project:
            with args.previous_project.open('rb') as project:
                restored = requests.post(args.api + '/project/import',
                    files={'file': (args.previous_project.name, project)}, timeout=180)
            restored.raise_for_status()
            imported = restored.json()
            write_json(case / 'import-verification.json', imported)
            settings['reconstruction_id'] = imported['project']['meshes'][0]['generation']['reconstruction_id']
        response = requests.post(args.api + '/reconstruct', files=files, data=settings, timeout=120)
    if not response.ok:
        rejection = dict(status=response.status_code, detail=response.text)
        write_json(case / 'submission-rejection.json', rejection)
        raise RuntimeError(f"Reconstruction request rejected: {response.status_code} {response.text}")
    submission = response.json()
    write_json(case / 'submission.json', dict(**submission, settings=settings))
    print(json.dumps(submission), flush=True)
    return submission


def watch(api, case, submission):
    with requests.get(api + '/status/' + submission['job_id'], stream=True,
                      timeout=(15, 180)) as stream:
        stream.raise_for_status()
        with (case / 'events.jsonl').open('a', encoding='utf-8') as events:
            for line in stream.iter_lines():
                if not line.startswith(b'data: '):
                    continue
                event = json.loads(line[6:])
                events.write(json.dumps(event) + '\n')
                events.flush()
                if event.get('log'):
                    print(event['log'], flush=True)
                if not event.get('done'):
                    continue
                write_json(case / 'completion.json', event)
                if event.get('error'):
                    raise RuntimeError(event['error'])
                source = Path(event['output_path'])
                destination = case / 'Lancia-Fulvia-Fusion-2.5.glb'
                with source.open('rb') as reader, destination.open('xb') as writer:
                    shutil.copyfileobj(reader, writer)
                import numpy as np
                import trimesh
                mesh = trimesh.load(destination, force='mesh', process=False)
                if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
                    raise RuntimeError('Exported GLB has no finite surface.')
                write_json(case / 'export-verification.json', dict(
                    vertices=len(mesh.vertices), faces=len(mesh.faces), bytes=destination.stat().st_size,
                    sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                    reconstruction=event.get('reconstruction')))
                print(f'Export reopened: {len(mesh.vertices)} vertices / {len(mesh.faces)} faces', flush=True)
                return
    raise RuntimeError('Status stream ended without completion; retain submission identity for inspection.')


if __name__ == '__main__':
    main()
