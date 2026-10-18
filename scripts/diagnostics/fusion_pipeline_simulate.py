"""Exercise real Fusion orchestration/reuse/assembly with synthetic inference.

DA3, Hunyuan and alignment are stand-ins; actual memory peaks of those models
and the native UI are deliberately not simulated. Run using the app venv.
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


def simulate(folder, count, mode, inline_geometry=False, model_headroom=False):
    import numpy as np
    import psutil
    import trimesh
    from PIL import Image
    from unittest.mock import patch
    from genie3d_api.fusion_engine import run_engine
    from genie3d_api.fusion_evidence import EvidenceBundle, file_identity, render_depth
    from genie3d_api.error_formatter import ReconstructionResourceError
    folder.mkdir(exist_ok=True)
    weights = folder/'weights/tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1'
    weights.mkdir(parents=True, exist_ok=True)
    (weights/'model.safetensors').write_bytes(b'synthetic identity; not model weights')
    photos = []
    for i in range(count):
        photo = folder/f'photo-{i}.png'
        Image.new('RGBA', (32, 32), ((i*37)%256, (i*61)%256, (i*83)%256, 255)).save(photo)
        photos.append(str(photo))
    shape = trimesh.creation.box([1., 1., 1.])
    generated, events = [], []
    def worker(target, *, args, kwargs, **options):
        info = psutil.Process().memory_info()
        events.append(dict(target=target, private_bytes=getattr(info, 'private', None), rss_bytes=info.rss))
        if 'extract_da3' in target:
            cameras, depths = [], []
            k = np.array([[28., 0, 16], [0, 28., 16], [0, 0, 1.]])
            for i in range(count):
                angle = 2*np.pi*i/count
                center = np.array([3*np.cos(angle), .4, 3*np.sin(angle)])
                forward = -center/np.linalg.norm(center)
                right = np.cross(forward, [0, 1, 0]); right /= np.linalg.norm(right)
                down = np.cross(forward, right)
                rotation = np.stack([right, down, forward])
                camera = np.eye(4); camera[:3,:3] = rotation; camera[:3,3] = -rotation@center
                cameras.append(camera)
                depths.append(render_depth(shape, k, camera, (32,32)))
            depth = np.stack(depths)
            EvidenceBundle(depth, np.repeat(k[None], count, 0), np.stack(cameras),
                np.ones_like(depth), depth > 0, [file_identity(p) for p in args[0]]).save(args[1])
            return dict(synthetic=True, cameras=count)
        if 'generate_hunyuan' in target:
            if mode == 'interrupted' and len(generated) == 2:
                raise ReconstructionResourceError('SIMULATED interruption before third candidate')
            generated.append(kwargs['seed'])
            shape.export(args[1])
            return dict(synthetic=True, vertices=len(shape.vertices), faces=len(shape.faces))
        if target != 'genie3d_api.fusion_patch_cells:cut_cells':
            raise ValueError(f'Unexpected simulation target: {target}')
        if inline_geometry:
            from genie3d_api.fusion_patch_cells import cut_cells
            if model_headroom:
                # Control-flow simulation on a twelve-triangle cube only.
                # This models the successful admission branch, not host safety
                # or real model memory. Never use with input/user geometry.
                from types import SimpleNamespace
                with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=4*1024**3)):
                    return cut_cells(args[0])
            return cut_cells(args[0])
        # Tiny CPU fixture uses the same dedicated interpreter as geometry
        # tests. Production model-worker launch admission is NOT tested here.
        # cut_cells retains its own 768 MiB guard. No production policy changes.
        result_path = Path(args[0]).parent/'simulation-cut-result.json'
        code = ('import json,sys; from pathlib import Path; '
                'from genie3d_api.fusion_patch_cells import cut_cells; '
                'Path(sys.argv[2]).write_text(json.dumps(cut_cells(sys.argv[1])))')
        child = subprocess.run([str(ROOT/'output/experiments/cadfit-runtime/Scripts/python.exe'),
            '-c',code,str(args[0]),str(result_path)],cwd=ROOT,capture_output=True,text=True,timeout=60,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        (result_path.parent/'simulation-cut.log').write_text(child.stdout+'\n'+child.stderr,encoding='utf-8')
        if child.returncode:
            raise RuntimeError('Synthetic geometry child failed: '+child.stderr[-2000:])
        return json.loads(result_path.read_text())
    # Some geometry calls omit kwargs, unlike model stage calls.
    def dispatch(target, *, args, kwargs=None, **options):
        return worker(target, args=args, kwargs=kwargs or {}, **options)
    expected_interrupt = False
    output = folder/f'{mode}.glb'
    previous = str(folder/'interrupted.reconstruction/state.json') if mode == 'resumed' else None
    def no_detail(paths, evidence, *unused):
        if evidence.pixel_transforms is not None:
            raise ValueError('Synthetic no-detail path requires missing pixel transforms')
        return [], None, {'status':'unavailable','reason':'Original-pixel camera transforms missing'}
    with patch('genie3d_api.gen_runner.WEIGHTS_PATH', str(folder/'weights')), \
         patch('genie3d_api.fusion_engine._revision', return_value='synthetic-fixed-revision'), \
         patch('genie3d_api.fusion_photo_detail.photo_detail_evidence', side_effect=no_detail), \
         patch('genie3d_api.isolated_worker.run_isolated', side_effect=dispatch), \
         patch('genie3d_api.fusion_engine.align_prior', side_effect=lambda m,e: (m,np.eye(4),dict(orientation_ambiguous=False))):
        try:
            result = run_engine(photos, output, mask_paths=photos, seed=123, previous_state=previous,
                log=lambda message: print(message, flush=True))
        except ReconstructionResourceError as error:
            if mode != 'interrupted' or 'SIMULATED interruption' not in str(error):
                raise
            expected_interrupt = True
            result = None
    state = json.loads(output.with_suffix('.reconstruction').joinpath('state.json').read_text())
    record = dict(mode=mode, photo_count=count, generated_seeds=generated, expected_interrupt=expected_interrupt,
        prior_count=len(state.get('priors',[])), evidence_reused=state.get('evidence_reused',False),
        events=events, regional=state.get('regional_fusion'), state_status=state['status'])
    if result:
        mesh = trimesh.load(output, force='mesh', process=False)
        record['geometry_hash'] = hashlib.sha256(np.asarray(mesh.vertices).tobytes()+np.asarray(mesh.faces).tobytes()).hexdigest()
        record['watertight'] = bool(mesh.is_watertight)
        record['faces'] = len(mesh.faces)
    write(folder/f'{mode}-simulation.json', record)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--case', choices=['clean','interrupted','resumed'])
    parser.add_argument('--count', type=int, default=5)
    parser.add_argument('--inline-geometry', action='store_true', help='Synthetic tiny fixture only; requires geometry runtime and avoids a second interpreter')
    parser.add_argument('--model-headroom', action='store_true', help='Model successful memory admission ONLY for hardcoded tiny cubes; not a memory acceptance test')
    args = parser.parse_args()
    if args.model_headroom and not args.inline_geometry:
        parser.error('--model-headroom requires --inline-geometry')
    output = args.output.resolve()
    if args.case:
        simulate(output, args.count, args.case, args.inline_geometry, args.model_headroom)
        return
    output.mkdir(parents=True, exist_ok=False)
    report = dict(status='running', cases=[], scope='synthetic inference; real engine/cache/assembly/export; direct CPU geometry child',
        inline_geometry=args.inline_geometry,
        modeled_geometry_headroom=args.model_headroom,
        exclusions=['DA3/Hunyuan inference', 'registration estimation', 'photo detail (synthetic evidence lacks pixel transforms)', 'native UI', 'production worker launch admission', 'mid-inference resume'],
        source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
            [Path(__file__),*sorted((ROOT/'genie3d_api').glob('fusion_*.py'))]})
    start = time.monotonic()
    try:
        for count in (5,20):
            folder = output/f'photos-{count}'
            folder.mkdir()
            for mode in ('clean','interrupted','resumed'):
                print(f'Running {count} photos / {mode}', flush=True)
                with (folder/f'{mode}.log').open('w',encoding='utf-8') as log:
                    child = subprocess.run([sys.executable,str(Path(__file__).resolve()),'--output',str(folder),
                        '--case',mode,'--count',str(count)]+(['--inline-geometry'] if args.inline_geometry else [])+(['--model-headroom'] if args.model_headroom else []),cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,
                        timeout=180,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if child.returncode:
                    raise RuntimeError(f'{count}/{mode} failed; inspect its saved log')
            results = {mode:json.loads((folder/f'{mode}-simulation.json').read_text()) for mode in ('clean','interrupted','resumed')}
            clean, interrupted, resumed = (results[k] for k in ('clean','interrupted','resumed'))
            checks = dict(interrupted_after_two=interrupted['expected_interrupt'] and interrupted['prior_count']==2,
                reused_two=len(clean['generated_seeds'])==4 and len(resumed['generated_seeds'])==2,
                reused_evidence=resumed['evidence_reused'],
                same_geometry=clean['geometry_hash']==resumed['geometry_hash'],
                actual_assembly=all(r['regional'].get('method')=='coverage-weighted direct region cuts and solid union' for r in (clean,resumed)),
                closed=clean['watertight'] and resumed['watertight'])
            report['cases'].append(dict(photo_count=count,checks=checks,results=results))
            write(output/'report.json',report)
        report['status']='passed' if all(all(c['checks'].values()) for c in report['cases']) else 'failed'
    except Exception as error:
        report.update(status='failed',error=str(error))
    finally:
        report['elapsed_seconds']=round(time.monotonic()-start,2)
        write(output/'report.json',report)
    print(json.dumps({k:report[k] for k in ('status','elapsed_seconds')},indent=2),flush=True)
    if report['status']!='passed': raise SystemExit(1)


if __name__=='__main__': main()
