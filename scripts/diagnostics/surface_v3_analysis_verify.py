"""Offline stage-1 analysis only. No app launch, inference or geometry changes.

Example (fresh folder):
  venv/Scripts/python.exe -m scripts.diagnostics.surface_v3_analysis_verify \
    --fixtures --output output/verification/surface-v3-stage1-NEW-ID
Add --input <saved.glb> to inspect original real geometry with nonblocking RAM telemetry.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import sys
import threading
import time

# Bound BLAS pools before importing numerical libraries, in this owned worker.
for name in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'

import numpy as np
import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces.analysis_v3 import AnalysisConfig, analyze, geometry_hash


def write_case(root, name, mesh, report):
    """Only serialize source geometry and recognition evidence, never a proposal."""
    folder = Path(root) / name
    folder.mkdir(parents=True, exist_ok=False)
    identity = geometry_hash(mesh.vertices, mesh.faces)
    if identity != report['source']['geometry_sha256']:
        raise ValueError('Overlay source/report identity mismatch')
    np.savez(folder / 'source.npz', vertices=mesh.vertices, faces=mesh.faces)
    (folder / 'analysis.json').write_text(json.dumps(report, indent=2, allow_nan=False), encoding='utf-8')
    payload = dict(name=name, vertices=np.asarray(mesh.vertices).ravel().tolist(), faces=np.asarray(mesh.faces).ravel().tolist(), analysis=report)
    (folder / 'overlay.json').write_text(json.dumps(payload, separators=(',', ':'), allow_nan=False), encoding='utf-8')
    return dict(name=name, geometry_sha256=identity, features=len(report['features']), curves=len(report['curves']),
                protected_vertices=len(report['protected_vertices']), unknown_vertices=len(report['unknown_vertices']),
                source_unchanged=True, accepted=False, policy='preserve')


def preview(root, names):
    """Render every stored source triangle; this changes display only."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    for name in names:
        with np.load(Path(root) / name / 'source.npz', allow_pickle=False) as data:
            points, faces = data['vertices'], data['faces']
        report = json.loads((Path(root) / name / 'analysis.json').read_text(encoding='utf-8'))
        fig = plt.figure(figsize=(8, 8))
        axis = fig.add_subplot(111, projection='3d')
        color = np.tile([.72, .74, .75, 1.], (len(faces), 1))
        feature_colors = {'plane': [.24, .55, .69, 1.], 'cylinder': [.31, .64, .47, 1.]}
        for feature in report['features']:
            color[np.asarray(feature['source_faces'], dtype=int)] = feature_colors[feature['kind']]
        triangles = points[faces]
        normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-15)
        light = np.asarray([.3, -.5, .8]); light /= np.linalg.norm(light)
        color[:, :3] *= (.55 + .45 * np.abs(normals @ light))[:, None]
        axis.add_collection3d(Poly3DCollection(triangles, facecolors=color, edgecolor='none'))
        risk = np.asarray(report['protected_vertices'], dtype=int)
        if len(risk):
            risk = risk[np.linspace(0, len(risk) - 1, min(len(risk), 2000), dtype=int)]
            axis.scatter(*points[risk].T, s=1.5, color='#b76331', alpha=.65)
        lo, hi = points.min(axis=0), points.max(axis=0); center = (lo + hi) / 2; radius = max(hi - lo) * .55
        axis.set(xlim=(center[0] - radius, center[0] + radius), ylim=(center[1] - radius, center[1] + radius),
                 zlim=(center[2] - radius, center[2] + radius), xlabel='Source X (model units)', ylabel='Source Y (model units)', zlabel='Source Z (model units)')
        axis.set_box_aspect((1, 1, 1))
        # Fixture/source conventions affect the camera only, never recognition.
        axis.view_init(elev=22, azim=36, vertical_axis='z' if name == 'noisy-boss' else 'y')
        axis.set_title(f'{name}: unchanged source + hypotheses\nAll {len(faces):,} original triangles', pad=16)
        fig.text(.5, .035, 'Blue: plane support · green: cylinder support · amber: protection/risk anchors', ha='center', fontsize=9)
        fig.tight_layout(rect=(0, .05, 1, .98))
        fig.savefig(Path(root) / name / 'preview.png', dpi=130); plt.close(fig)
        del triangles, normals, color
    columns = min(2, len(names)); rows = (len(names) + columns - 1) // columns
    fig, axes = plt.subplots(rows, columns, figsize=(8 * columns, 8 * rows), squeeze=False)
    for axis in axes.ravel():
        axis.axis('off')
    for axis, name in zip(axes.ravel(), names):
        axis.imshow(plt.imread(Path(root) / name / 'preview.png'))
    fig.suptitle('Stage 1 — recognition only; source geometry preserved', fontsize=16)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=.96, wspace=0, hspace=0)
    fig.savefig(Path(root) / 'preview.png', dpi=110); plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixtures', action='store_true')
    parser.add_argument('--input', action='append', default=[])
    parser.add_argument('--input-label', action='append', default=[], help='Optional display-only label for each --input; never detector input')
    parser.add_argument('--output', required=True)
    parser.add_argument('--timeout', type=float, default=180.)
    args = parser.parse_args()
    if not args.fixtures and not args.input:
        parser.error('Choose --fixtures or --input')
    if args.input_label and (len(args.input_label) != len(args.input) or
                            any(not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}', label) for label in args.input_label)):
        parser.error('Provide one safe display label per input')
    if not np.isfinite(args.timeout) or not 1 <= args.timeout <= 600:
        parser.error('Timeout must be 1..600 seconds')
    root = Path(args.output).resolve(); root.mkdir(parents=True, exist_ok=False)
    started = time.monotonic(); stop = threading.Event(); process = psutil.Process()
    resources = dict(peak_sampled_rss_bytes=0, minimum_available_ram_bytes=psutil.virtual_memory().available,
                     available_ram_reserve_bytes=0, scope='Owned CPU diagnostic process; no GPU/model inference; RAM telemetry is nonblocking')
    report = dict(status='running', stage='recognition-only', accepted=False, cases=[], resources=resources)
    def sample():
        while not stop.is_set():
            resources['peak_sampled_rss_bytes'] = max(resources['peak_sampled_rss_bytes'], process.memory_info().rss)
            resources['minimum_available_ram_bytes'] = min(resources['minimum_available_ram_bytes'], psutil.virtual_memory().available)
            stop.wait(.1)
    sampler = threading.Thread(target=sample, daemon=True); sampler.start()
    def check_cancel():
        if time.monotonic() - started > args.timeout:
            raise TimeoutError('Analysis stage budget exceeded; source retained')
    try:
        jobs = []
        if args.fixtures:
            from scripts.diagnostics.surface_v2_features_verify import boss, organic
            jobs += [('noisy-boss', boss), ('organic', organic)]
        for i, path in enumerate(args.input):
            jobs.append((args.input_label[i] if args.input_label else f'source-{i + 1}', Path(path)))
        if len({name for name, _ in jobs}) != len(jobs):
            raise ValueError('Analysis display labels must be unique')
        for name, job in jobs:
            byte_hash = None
            if callable(job):
                mesh = job()
                if name == 'noisy-boss':
                    rng = np.random.default_rng(43)
                    mesh.vertices += rng.normal(0, max(mesh.extents) * .006, (len(mesh.vertices), 1)) * mesh.vertex_normals
            else:
                if job.stat().st_size > 256 * 1024**2:
                    raise ValueError('Source GLB exceeds 256 MiB diagnostic upload budget')
                from genie3d_api.surfaces.document import load_mesh
                data = job.read_bytes(); byte_hash = hashlib.sha256(data).hexdigest(); mesh = load_mesh(data); del data
            identity = geometry_hash(mesh.vertices, mesh.faces)
            analysis = analyze(mesh, AnalysisConfig(), source_bytes_sha256=byte_hash, check_cancel=check_cancel)
            if geometry_hash(mesh.vertices, mesh.faces) != identity:
                raise RuntimeError('Source was changed by analysis')
            case = write_case(root, name, mesh, analysis)
            if byte_hash is not None:
                case['source_file_unchanged'] = hashlib.sha256(job.read_bytes()).hexdigest() == byte_hash
                if not case['source_file_unchanged']:
                    raise RuntimeError('Source file changed during analysis')
            report['cases'].append(case)
            del mesh, analysis
        report.update(status='completed-analysis', qualification='Detector evidence only; no reconstruction or quality acceptance')
    except BaseException as error:
        report.update(status='failed', error=f'{type(error).__name__}: {error}')
        raise
    finally:
        stop.set(); sampler.join(2); resources['elapsed_seconds'] = time.monotonic() - started
        (root / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
