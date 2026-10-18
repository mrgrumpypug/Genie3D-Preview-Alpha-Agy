"""Save a completed real reconstruction as a new, self-contained project."""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.project_service import ProjectService


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--mesh', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--name', default='Fusion 2.5 result')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Choose a new project path; existing projects are never replaced.')
    state = json.loads((args.source / 'state.json').read_text(encoding='utf-8'))
    if state['status'] != 'complete' or not state.get('regional_fusion', {}).get('accepted'):
        raise ValueError('Only a completed accepted reconstruction can be packaged.')
    generation = dict(**state['settings'], reconstruction_id=state['reconstruction_id'],
                      pipeline='fusion-2.5-surface-transfer-v1', input_count=len(state['sources']), model_id='genie-fusion')
    photos = [args.source / source['image'] for source in state['sources']]
    for path in photos:
        if not path.resolve().is_relative_to(args.source.resolve()):
            raise ValueError('Photograph path escapes reconstruction')
    ProjectService.save_project(str(args.output), dict(name=args.name, active_mesh_id='fused',
        meshes=[dict(id='fused', generation=generation)]), mesh_bytes_list=[args.mesh.read_bytes()],
        multi_image_bytes_list=[path.read_bytes() for path in photos],
        multi_image_filenames=[f'photo-{index+1:02}.png' for index in range(len(photos))],
        reconstruction_dirs=[str(args.source)])
    with zipfile.ZipFile(args.output) as archive:
        if archive.testzip() is not None:
            raise ValueError('Project archive failed CRC verification')
        project = json.loads(archive.read('project.json'))
        payload = archive.read(project['meshes'][0]['path'])
        if hashlib.sha256(payload).digest() != hashlib.sha256(args.mesh.read_bytes()).digest():
            raise ValueError('Saved project mesh differs from exported result')
    print(json.dumps(dict(project=str(args.output), bytes=args.output.stat().st_size,
        sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        original_photos=len(project['multi_sources']), mesh_bytes_identical=True)))


if __name__ == '__main__':
    main()
