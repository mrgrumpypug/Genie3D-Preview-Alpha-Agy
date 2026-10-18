"""Repeatable CPU buffer verification. Run with the application venv Python.

No models, user images or memory cleaners. Every memory case is a fresh process.
Results are synthetic candidate-buffer measurements, not full Fusion acceptance.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def write(path, data):
    path.write_text(json.dumps(data, indent=2), encoding='utf-8')


def worker(mode, output, count, side):
    import gc
    import numpy as np
    import psutil
    import trimesh
    from genie3d_api.fusion_buffers import DiskMeshes, load_geometry, save_geometry
    process = psutil.Process()
    def memory():
        info = process.memory_info()
        return dict(rss=info.rss, private=getattr(info, 'private', None),
                    available=psutil.virtual_memory().available)
    if mode == 'fixture':
        x, y = np.meshgrid(np.linspace(-1, 1, side), np.linspace(-1, 1, side))
        vertices = np.column_stack((x.ravel(), y.ravel(), (.05*np.sin(x*3)*np.cos(y*2)).ravel()))
        cells = (np.arange(side-1)[:, None]*side + np.arange(side-1)).ravel()
        faces = np.concatenate((np.column_stack((cells, cells+1, cells+side)),
                                np.column_stack((cells+1, cells+side+1, cells+side))))
        for i in range(count):
            mesh = trimesh.Trimesh(vertices=vertices + [0, 0, i*.00001], faces=faces, process=False)
            save_geometry(output/f'candidate-{i}.npz', mesh)
        return dict(vertices=len(vertices), faces=len(faces), count=count, side=side)
    paths = [output/f'candidate-{i}.npz' for i in range(count)]
    baseline = memory()
    samples, digests = [], []
    retained = []
    sequence = DiskMeshes(paths)
    for i in range(count):
        if memory()['available'] < 512*1024**2:
            raise RuntimeError('Diagnostic stopped below 512 MiB available RAM; no result is a pass.')
        mesh = load_geometry(paths[i]) if mode == 'memory' else sequence[i]
        digest = hashlib.sha256()
        digest.update(np.asarray(mesh.vertices).tobytes())
        digest.update(np.asarray(mesh.faces).tobytes())
        digests.append(digest.hexdigest())
        if mode == 'memory':
            retained.append(mesh)
        del mesh
        gc.collect()
        samples.append(memory())
    return dict(mode=mode, count=count, baseline=baseline, boundaries=samples,
                geometry_hashes=digests, measurement='process private commit and RSS at settled boundaries; not allocator-exact peaks',
                retained_growth_bytes=(samples[-1]['private']-baseline['private']) if baseline['private'] is not None else None,
                max_boundary_private_bytes=max(s['private'] or 0 for s in samples))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--worker', choices=['fixture', 'memory', 'disk'])
    parser.add_argument('--count', type=int, default=20)
    parser.add_argument('--side', type=int, default=256)
    args = parser.parse_args()
    output = args.output.resolve()
    if args.worker:
        result = worker(args.worker, output, args.count, args.side)
        write(output/f'{args.worker}-{args.count}.json', result)
        return
    output.mkdir(parents=True, exist_ok=False)
    report = dict(status='running', scope='synthetic candidate buffers and focused CPU regressions',
                  exclusions=['GPU inference', '20-photo DA3', 'native UI leak', 'full pause/resume'],
                  counts=[3, 5, 10, 20], side=args.side, commands=[], cases=[], checks={},
                  source_hashes={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                      [Path(__file__), *sorted((ROOT/'genie3d_api').glob('fusion_*.py'))]})
    report_path = output/'report.json'
    started = time.monotonic()
    def run(label, command):
        print(f'Running {label}', flush=True)
        entry = dict(label=label, command=[str(v) for v in command])
        report['commands'].append(entry)
        write(report_path, report)
        with (output/f'{label}.log').open('w', encoding='utf-8') as log:
            completed = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                timeout=180, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        entry['returncode'] = completed.returncode
        write(report_path, report)
        if completed.returncode:
            raise RuntimeError(f'{label} failed; inspect {label}.log')
    try:
        for name in ('test_fusion_buffers.py', 'test_fusion_integration.py', 'test_fusion_resources.py'):
            run(name[:-3], [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', name])
        geometry_python = ROOT/'output/experiments/cadfit-runtime/Scripts/python.exe'
        run('geometry', [str(geometry_python), '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_fusion_patch_cells.py'])
        base = [sys.executable, str(Path(__file__).resolve()), '--output', str(output), '--side', str(args.side)]
        run('fixture', base + ['--worker', 'fixture', '--count', '20'])
        for count in report['counts']:
            case = {'count': count}
            for mode in ('memory', 'disk'):
                run(f'{mode}-{count}', base + ['--worker', mode, '--count', str(count)])
                case[mode] = json.loads((output/f'{mode}-{count}.json').read_text())
            case['exact_geometry'] = case['memory']['geometry_hashes'] == case['disk']['geometry_hashes']
            report['cases'].append(case)
            write(report_path, report)
        last = report['cases'][-1]
        old = last['memory']['retained_growth_bytes']
        new = last['disk']['retained_growth_bytes']
        disk_growth = [c['disk']['retained_growth_bytes'] for c in report['cases']]
        # Allow 16 MiB allocator/run noise; a retained set of this fixture is
        # about 90 MiB. This threshold is a diagnostic gate, not a RAM budget.
        report['checks'] = dict(exact_geometry_all_counts=all(c['exact_geometry'] for c in report['cases']),
            lower_retained_private_at_20=old is not None and new is not None and new < old,
            substantial_reduction_at_20=old is not None and new is not None and old-new >= 32*1024**2,
            disk_boundary_growth_bounded=all(v is not None for v in disk_growth) and max(disk_growth)-min(disk_growth) <= 16*1024**2)
        report['status'] = 'passed' if all(report['checks'].values()) else 'failed'
    except Exception as error:
        report.update(status='failed', error=str(error))
    finally:
        report['elapsed_seconds'] = round(time.monotonic()-started, 2)
        write(report_path, report)
    print(json.dumps({k: report[k] for k in ('status', 'checks', 'elapsed_seconds')}, indent=2), flush=True)
    if report['status'] != 'passed':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
