"""Repeatable, bounded CPU qualification; never calls the running API or loads AI.

Run with the application Python and a fresh --output directory. Checks actual
UV subprocess ownership, export reopen/geometry/material invariants, repeatability
and old/new semantic voting on identical meshes. Reports real-model acceptance
as unrun regardless of fixture success.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    # Bound library pools before imports; no parent/app environment changes.
    for name in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
        os.environ[name] = '2'

    import numpy as np
    from PIL import Image
    import trimesh
    from genie3d_api.materials import get_material_capabilities, run_material_intelligence_pipeline
    from genie3d_api.materials.material_seg3d_provider import MaterialSeg3DProvider
    from genie3d_api.materials.supra_tex_provider import SupraTexMaterialProvider
    from genie3d_api.worker_job import WorkerJob
    from tests.test_material_runtime import reference_regularize

    report = {'schema_version': 1, 'status': 'running', 'cpu_fixture_only': True,
              'real_model_acceptance': 'not_run', 'real_photo_quality': 'not_run',
              'capabilities': get_material_capabilities(), 'checks': {}}
    started = time.monotonic()
    try:
        # Own only our diagnostic process tree, never the desktop/backend.
        with (output / 'tests.log').open('w', encoding='utf-8') as log:
            process = subprocess.Popen([sys.executable, '-m', 'unittest', 'tests.test_material_runtime',
                                        'tests.test_dual_material_intelligence', '-v'],
                                       cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            owner = WorkerJob()
            try:
                owner.assign(process)
                process.wait(timeout=180)
            finally:
                owner.terminate()
                owner.close()
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=10)
        report['checks']['unit_and_fixture_tests'] = process.returncode == 0

        mesh = trimesh.creation.icosphere(subdivisions=5)
        labels = np.random.default_rng(1923).integers(0, 9, len(mesh.faces), dtype=np.int32)
        # Materialize identical adjacency before timing either algorithm.
        _ = mesh.face_adjacency_angles
        before = time.perf_counter()
        expected = reference_regularize(mesh, labels)
        previous_seconds = time.perf_counter() - before
        before = time.perf_counter()
        actual = MaterialSeg3DProvider.regularize_face_materials(mesh, labels)
        current_seconds = time.perf_counter() - before
        report['checks']['regularizer_exact_equivalence'] = bool(np.array_equal(expected, actual))
        report['regularizer'] = {'faces': len(mesh.faces), 'previous_seconds': previous_seconds,
                                 'current_seconds': current_seconds,
                                 'speedup': previous_seconds / max(current_seconds, 1e-9)}

        # Existing deterministic UVs isolate atlas/semantic repeatability from
        # native unwrap implementation/version changes. Real unwrap tested above.
        fixture = trimesh.creation.icosphere(subdivisions=2)
        fixture.visual = trimesh.visual.TextureVisuals(
            uv=(fixture.vertices[:, :2] + 1) / 2)
        image = Image.new('RGBA', (64, 64), (120, 85, 40, 255))
        reference = output / 'synthetic-reference.png'
        image.save(reference)
        hashes = []
        for index in range(2):
            events = []
            # Installed learned models are qualified in the real-model harness,
            # never silently loaded by this CPU-only regression command.
            local_provider = MaterialSeg3DProvider(weights_dir=str(output / 'no-trained-models'))
            with patch('genie3d_api.materials.get_material_seg3d_provider', return_value=local_provider), \
                 patch('genie3d_api.materials.get_supra_tex_provider', return_value=SupraTexMaterialProvider(allow_local_heuristic=True)):
                obj, material_report = run_material_intelligence_pipeline(
                    fixture, str(reference), advanced_pbr=True, semantic_materials=True,
                    work_dir=str(output / f'run-{index}'), log=events.append)
            target = output / f'fixture-{index}.glb'
            obj.export(target)
            reopened = trimesh.load(target, force='scene', process=False)
            hashes.append(hashlib.sha256(target.read_bytes()).hexdigest())
            report['checks'][f'run_{index}_both_providers_applied'] = all(
                material_report[key]['applied'] for key in ('advanced_pbr', 'semantic_materials'))
            report['checks'][f'run_{index}_geometry_preserved'] = (
                sum(len(item.faces) for item in reopened.geometry.values()) == len(fixture.faces)
                and bool(np.allclose(reopened.bounds, fixture.bounds, atol=1e-6)))
            report['checks'][f'run_{index}_embedded_maps'] = all(
                item.visual.material.baseColorTexture is not None
                and item.visual.material.metallicRoughnessTexture is not None
                and item.visual.material.normalTexture is not None
                for item in reopened.geometry.values())
            (output / f'run-{index}.json').write_text(json.dumps(material_report, indent=2), encoding='utf-8')
            (output / f'run-{index}.log').write_text('\n'.join(events), encoding='utf-8')
        report['export_sha256'] = hashes
        report['checks']['repeatable_glb_bytes'] = hashes[0] == hashes[1]
        report['status'] = 'passed' if all(report['checks'].values()) else 'failed'
    except Exception as error:
        report.update(status='failed', error=f'{type(error).__name__}: {error}')
    finally:
        paths = [*sorted((ROOT / 'genie3d_api/materials').glob('*.py')),
                 ROOT / 'genie3d_api/isolated_worker.py', Path(__file__),
                 ROOT / 'tests/test_material_runtime.py']
        report['source_sha256'] = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                                   for path in paths}
        report['elapsed_seconds'] = time.monotonic() - started
        (output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'status': report['status'], 'report': str(output / 'report.json'),
                      'regularizer': report.get('regularizer'), 'error': report.get('error')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
