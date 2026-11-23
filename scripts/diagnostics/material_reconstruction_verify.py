"""Saved-mesh local reconstruction acceptance harness. Never activates an app result."""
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mesh', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--stage', choices=['camera', 'estimate', 'paint', 'project', 'full'], default='full')
    parser.add_argument('--prepared-uv', type=Path)
    parser.add_argument('--prepared-proposal', type=Path)
    parser.add_argument('--prepared-views', type=Path)
    parser.add_argument('--prepared-maps', type=Path)
    parser.add_argument('--camera', type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    if args.prepared_uv:
        import shutil
        shutil.copyfile(args.prepared_uv, out / 'uv-checkpoint.npz')
    import numpy as np
    from PIL import Image
    import trimesh
    last_check, failed_checks = 0., 0
    def check():
        nonlocal last_check, failed_checks
        if time.monotonic()-last_check < 3:
            return
        last_check = time.monotonic()
        try:
            with urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=15) as response:
                health = json.load(response)
        except (OSError, TimeoutError):
            failed_checks += 1
            if failed_checks >= 3:
                raise RuntimeError('App health unreachable repeatedly; diagnostic yielded')
            return
        failed_checks = 0
        if health.get('lifecycle_state') != 'IDLE':
            raise RuntimeError('Diagnostic yielded to application work')
    report = {'status': 'running', 'stage': args.stage, 'visual_acceptance': 'pending'}
    import psutil
    import threading
    stop = threading.Event()
    peak_rss, minimum_free = 0, psutil.virtual_memory().available
    def monitor():
        nonlocal peak_rss, minimum_free
        parent = psutil.Process()
        while not stop.wait(.2):
            total = 0
            try:
                for process in [parent, *parent.children(recursive=True)]:
                    try:
                        total += process.memory_info().rss
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                peak_rss = max(peak_rss, total)
                minimum_free = min(minimum_free, psutil.virtual_memory().available)
            except psutil.NoSuchProcess:
                pass
    sampler = threading.Thread(target=monitor, daemon=True)
    sampler.start()
    digest = lambda path: hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()
    original = digest(args.mesh)
    log_file = (out / 'events.txt').open('w', encoding='utf-8')
    def log(message):
        print(message, flush=True)
        log_file.write(str(message)+'\n')
        log_file.flush()
    try:
        check()
        if args.stage == 'estimate':
            from genie3d_api.materials.supermat_runtime import estimate
            report['inference'] = estimate([args.reference.resolve()], out / 'maps', log=log, check_cancel=check)
        else:
            mesh = trimesh.load(args.mesh, force='mesh', process=False)
            image = np.asarray(Image.open(args.reference).convert('RGBA'))
            if args.stage == 'project':
                from genie3d_api.materials.observations import MaterialCamera, render_preview
                from genie3d_api.materials.reconstruction_bake import SurfaceObservation, bake
                with np.load(args.prepared_uv, allow_pickle=False) as arrays:
                    mesh = trimesh.Trimesh(mesh.vertices[arrays['mapping']], arrays['faces'], process=False,
                        visual=trimesh.visual.TextureVisuals(uv=arrays['uv']))
                camera = MaterialCamera.from_dict(json.loads(args.camera.read_text()))
                albedo = np.asarray(Image.open(args.prepared_maps/'albedo.png'))
                orm = np.asarray(Image.open(args.prepared_maps/'orm.png'))
                color, physical, coverage, _, stats = bake(mesh, mesh.visual.uv,
                    [SurfaceObservation(camera, albedo, orm, image[..., 3])], 2048, log=log, check_cancel=check)
                Image.fromarray(render_preview(mesh, camera, color, mesh.visual.uv)).save(out/'reference-render.png')
                report['coverage'] = stats
            elif args.stage == 'paint':
                from genie3d_api.isolated_worker import run_isolated
                report['paint'] = run_isolated('genie3d_api.materials.reconstruction_worker:paint_proposal',
                    kwargs={'mesh_path': str(args.mesh.resolve()), 'reference_path': str(args.reference.resolve()),
                            'output_path': str(out / 'proposal.glb'), 'texture_size': 2048,
                            'uv_path': str(out / 'uv-checkpoint.npz'),
                            'prepared_views': str(args.prepared_views.resolve()) if args.prepared_views else None},
                    log=log, check_cancel=check, timeout_s=900, work_dir=out / 'paint-worker')
            elif args.stage == 'camera':
                from genie3d_api.materials.observations import fit_reference_camera, render_preview
                camera, fit = fit_reference_camera(mesh, image, log=log, check_cancel=check)
                (out / 'camera.json').write_text(json.dumps(camera.to_dict(), indent=2))
                Image.fromarray(render_preview(mesh, camera)).save(out / 'aligned-clay.png')
                report['camera'] = fit
            else:
                from genie3d_api.materials.reconstruction import reconstruct
                result, metadata = reconstruct(mesh, args.reference.resolve(), out,
                    log=log, check_cancel=check, prepared_proposal=args.prepared_proposal)
                result.export(out / 'result.glb')
                report['reconstruction'] = metadata
        report['status'] = 'completed'
    except Exception as error:
        import traceback
        report['status'], report['error'] = 'failed', str(error)
        log(traceback.format_exc())
    finally:
        stop.set(); sampler.join(timeout=2)
        report['memory'] = {'peak_process_tree_rss_bytes': peak_rss,
                            'minimum_system_available_bytes': minimum_free,
                            'note': 'RSS sum can count shared pages more than once'}
        report['source_unchanged'] = original == digest(args.mesh)
        (out / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        log_file.close()
    return 0 if report['status'] == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
