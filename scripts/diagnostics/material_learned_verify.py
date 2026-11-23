"""Real CUDA inference repeatability and saved-asset round trip; no app writes.

Use application Python, --reference, --mesh and a fresh --output directory.
This runs installed weights, never downloads, and leaves the source untouched.
Successful structural checks do not imply visual or print acceptance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        while block := stream.read(8 * 1024 * 1024):
            result.update(block)
    return result.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', required=True, type=Path)
    parser.add_argument('--mesh', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    # Read-only admission check. Never cancel or pause another job.
    with urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=5) as response:
        health = json.load(response)
    if health.get('status') != 'ok' or health.get('lifecycle_state') != 'IDLE':
        raise RuntimeError('Local backend must be idle before real material qualification')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    import numpy as np
    import psutil
    import trimesh
    from genie3d_api.materials import get_material_seg3d_provider, run_material_intelligence_pipeline
    from genie3d_api.materials.learned_runtime import predict, inspect_runtime

    report = {'status': 'running', 'checks': {}, 'visual_acceptance': 'pending',
              'print_acceptance': 'not_qualified'}
    started = time.monotonic()
    source_hash = digest(args.mesh)
    children_before = {child.pid for child in psutil.Process().children()}
    try:
        provider = get_material_seg3d_provider()
        root = Path(provider.weights_dir)
        runtime = inspect_runtime(root)
        if runtime is None:
            raise RuntimeError('Installed semantic runtime has not been qualified')
        predictions, inference_reports = [], []
        for index in range(2):
            print(f'Trained reference pass {index + 1}/2', flush=True)
            labels, inference = predict(root, str(args.reference.resolve()), runtime['default_category'],
                                         log=lambda message: print(message, flush=True), check_cancel=lambda: None)
            predictions.append(hashlib.sha256(labels.tobytes()).hexdigest())
            inference_reports.append(inference)
            np.save(output / f'labels-{index}.npy', labels, allow_pickle=False)
        report['prediction_sha256'] = predictions
        report['inference'] = inference_reports
        report['checks']['repeated_prediction_identical'] = predictions[0] == predictions[1]

        source = trimesh.load(args.mesh, force='scene', process=False)
        face_count = sum(len(mesh.faces) for mesh in source.geometry.values())
        images = [np.asarray(mesh.visual.material.baseColorTexture)
                  for mesh in source.geometry.values()
                  if getattr(mesh.visual.material, 'baseColorTexture', None) is not None]
        print(f'Trained mesh assignment/export: {face_count} triangles', flush=True)
        result, pipeline = run_material_intelligence_pipeline(source, str(args.reference.resolve()),
            semantic_materials=True, work_dir=str(output), log=lambda message: print(message, flush=True))
        target = output / 'trained-semantic.glb'
        result.export(target)
        reopened = trimesh.load(target, force='scene', process=False)
        report['checks'].update({
            'trained_inference': bool(pipeline['semantic_materials']['diagnostics']['learned_inference']),
            'faces_preserved': sum(len(mesh.faces) for mesh in reopened.geometry.values()) == face_count,
            'bounds_preserved': bool(np.allclose(source.bounds, reopened.bounds, atol=1e-6)),
            'source_unchanged': digest(args.mesh) == source_hash,
            'workers_released': not ({child.pid for child in psutil.Process().children()} - children_before),
            'textures_preserved': all(any(np.array_equal(np.asarray(mesh.visual.material.baseColorTexture), image)
                                         for image in images)
                                      for mesh in reopened.geometry.values()) if images else True,
        })
        report['pipeline'] = pipeline
        report['output'] = str(target)
        report['status'] = 'passed' if all(report['checks'].values()) else 'failed'
    except Exception as error:
        report['status'] = 'failed'
        report['error'] = str(error)
        raise
    finally:
        report['elapsed_seconds'] = round(time.monotonic() - started, 3)
        (output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'status': report['status'], 'checks': report['checks']}), flush=True)
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
