"""Replay unchanged learned maps through the real Fusion material camera/bake path.

No model runs or active-project changes. Every replayed image must match the
original estimator input byte-for-byte after decoding, including generated views.
"""
import argparse
import hashlib
import json
import shutil
import sys
import time
import urllib.request
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import psutil
import trimesh
from PIL import Image

from genie3d_api.materials.fusion_observations import prepare_fusion_observations
from genie3d_api.materials.reconstruction import reconstruct, surface_hash


def replay(source, materials, destination):
    destination.mkdir(parents=True, exist_ok=False)
    sources = prepare_fusion_observations(source / 'state.json', destination / 'observations')
    old_report = json.loads((materials / 'reconstruction.json').read_text())
    old_input = materials / 'input.glb'
    original_sha = hashlib.file_digest(old_input.open('rb'), 'sha256').hexdigest()
    mesh = trimesh.load(old_input, process=False)
    receipt = {'mode': 'explicit_saved_learned_maps_replay', 'fresh_inference': False,
               'original_input_sha256': original_sha, 'replayed_inputs': []}

    last_health = 0.
    def check():
        nonlocal last_health
        if time.monotonic()-last_health > 3:
            last_health = time.monotonic()
            with urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=10) as response:
                if json.load(response).get('lifecycle_state') != 'IDLE':
                    raise RuntimeError('Diagnostic yielded to active application work')

    def cached_estimate(images, output, **_):
        observed = output.name == 'reference-estimate'
        for index, path in enumerate(images):
            previous = materials / ('observations/observed-'+str(index)+'.png' if observed else 'generated-'+str(index)+'.png')
            np.testing.assert_array_equal(np.asarray(Image.open(path)), np.asarray(Image.open(previous)),
                                          err_msg='Estimator input changed; fresh inference required')
            receipt['replayed_inputs'].append({'kind': 'observed' if observed else 'generated', 'index': index,
                'decoded_input_identical': True,
                'albedo_sha256': hashlib.file_digest((materials / output.name / str(index) / 'albedo.png').open('rb'), 'sha256').hexdigest()})
            shutil.copytree(materials / output.name / str(index), output / str(index))
        report = old_report['inference']['reference'] if observed else old_report['inference']
        return dict(report, diagnostic_replay=True)

    def cached_regions(*args, **kwargs):
        if args[0] != 'genie3d_api.materials.reconstruction_worker:region_mask':
            raise RuntimeError('Unexpected model invocation during CPU-only replay')
        np.testing.assert_array_equal(np.asarray(Image.open(kwargs['kwargs']['image_path'])),
                                      np.asarray(Image.open(materials / 'observations/observed-0.png')))
        shutil.copyfile(materials / 'sam-regions.npz', kwargs['kwargs']['output_path'])
        return dict(old_report['segmentation'], diagnostic_replay=True)

    # Admission and bounded workspaces remain the production implementation.
    with patch('genie3d_api.materials.supermat_runtime.estimate', side_effect=cached_estimate), \
         patch('genie3d_api.isolated_worker.run_isolated', side_effect=cached_regions):
        result, report = reconstruct(mesh, Path(sources[0]['image']), destination,
            atlas_size=1024, calibrated_sources=sources, prepared_proposal=materials / 'proposal.glb',
            log=lambda value: print(value, flush=True), check_cancel=check)
    result.export(destination / 'result.glb')
    reopened = trimesh.load(destination / 'result.glb', process=False)
    from genie3d_api.materials.reconstruction import load_surface
    receipt['surface_preserved'] = surface_hash(load_surface(reopened)) == surface_hash(load_surface(mesh))
    receipt['original_input_unchanged'] = original_sha == hashlib.file_digest(old_input.open('rb'), 'sha256').hexdigest()
    receipt['before_coverage'], receipt['after_coverage'] = old_report['coverage'], report['coverage']
    receipt['status'] = 'PASS' if receipt['surface_preserved'] and receipt['original_input_unchanged'] else 'FAIL'
    (destination / 'replay-report.json').write_text(json.dumps(receipt, indent=2))
    print(json.dumps({key: value for key, value in receipt.items() if key not in ('before_coverage', 'after_coverage', 'replayed_inputs')}), flush=True)
    print(json.dumps({'observed_fraction': report['coverage']['observed_fraction']}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--materials', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        replay(args.source.resolve(), args.materials.resolve(), args.output.resolve())
    except Exception as error:
        import traceback
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / 'replay-failure.json').write_text(json.dumps({'status': 'FAIL', 'error': str(error),
            'traceback': traceback.format_exc()}, indent=2))
        raise
