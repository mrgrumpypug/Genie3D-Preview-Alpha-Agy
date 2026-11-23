"""Bounded real SUPRA Qwen 2D prediction; does not enable full 3D PBR.

Runs pinned upstream model/forward code, original resolution/weights and native
Torch attention, with explicit optional app-owned placement adapters. Monitors only its owned child, retaining all
failure evidence. Never calls generation routes or replaces a user asset.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
REVISION = 'e1c5c02805225d33b82fc9d69dd5ebd623d1f2e0'


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        while block := stream.read(8 * 1024 * 1024):
            result.update(block)
    return result.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--timeout', type=int, default=300)
    parser.add_argument('--camera-only', action='store_true', help='Qualify the separate real MoGe camera estimate')
    placement = parser.add_mutually_exclusive_group()
    placement.add_argument('--mapped-offload', action='store_true', help='Retain original CPU checkpoint views instead of copying completed blocks back')
    placement.add_argument('--streamed-checkpoints', action='store_true', help='Load only the active GPU block using bounded checkpoint reads')
    args = parser.parse_args()
    if args.camera_only and (args.mapped_offload or args.streamed_checkpoints):
        parser.error('camera-only does not use Qwen placement options')
    if not 1 <= args.timeout <= 600:
        parser.error('timeout must be 1..600 seconds')
    with urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=5) as response:
        health = json.load(response)
    if health.get('lifecycle_state') != 'IDLE':
        raise RuntimeError('Backend must be idle; no running work will be interrupted')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    source = ROOT / 'output/experiments/supratex-source'
    weights = ROOT / 'models/weights/supratex-upstream'
    python = ROOT / 'output/experiments/supratex-frontend-runtime/Scripts/python.exe'
    runtime = source / 'deployment/runtime/qwen'
    import psutil
    from PIL import Image, ImageChops
    from genie3d_api.worker_job import WorkerJob

    report = {'status': 'running', 'scope': 'trained_camera_estimation_only' if args.camera_only else 'trained_2d_material_prediction_only',
              'full_3d_pbr_qualified': False, 'visual_acceptance': 'pending', 'checks': {}}
    process = None
    owner = WorkerJob()
    started = time.monotonic()
    try:
        def wait_for_headroom():
            """Compatibility hook: diagnostics do not wait for guessed RAM headroom."""
        wait_for_headroom()
        revision = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
        dirty = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=no'], text=True).strip()
        if revision != REVISION or dirty:
            raise RuntimeError('Upstream source must match its clean pinned revision')
        receipt = json.loads((weights / ('moge-artifacts.json' if args.camera_only else 'qwen-artifacts.json')).read_text())
        records = receipt['files']
        if not args.camera_only:
            records = records + [next(item for item in json.loads((weights / 'artifacts.json').read_text())['files']
                       if item['file'].replace('\\', '/') == 'supra-tex/material/adapter_model.safetensors')]
        for item in records:
            path = (weights / item['file']).resolve()
            if not path.is_relative_to(weights) or path.stat().st_size != item['bytes'] or digest(path) != item['sha256']:
                raise ValueError('Material artifact hash/size mismatch')
            if path.suffix == '.safetensors':
                print(f'Verified trained artifact: {path.name}', flush=True)
        report['checks']['artifact_hashes'] = True
        report['source_revision'] = revision
        spec = importlib.util.spec_from_file_location('upstream_material_preprocess', source / 'supratex/frontend/preprocess.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        prepared, prepared_rgb, _ = module.prepare_image(args.reference, output_dir=output / 'condition', use_input_alpha=True)
        condition = output / 'condition-1024.png'
        with Image.open(prepared) as image:
            image.convert('RGBA').resize((1024, 1024), Image.Resampling.LANCZOS).save(condition)
        report['source_sha256'] = digest(args.reference)
        env = os.environ.copy()
        env.update(PYTHONPATH=str(runtime), PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1',
            PYTHONUNBUFFERED='1', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false',
            OMP_NUM_THREADS='2', MKL_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2',
            CUBLAS_WORKSPACE_CONFIG=':4096:8', DIFFSYNTH_ATTENTION_IMPLEMENTATION='torch',
            SUPRATEX_LOW_VRAM='1', GENIE_MATERIAL_PROFILE='1')
        if args.streamed_checkpoints:
            env['GENIE_MATERIAL_DETERMINISTIC'] = '1'
        report['deterministic_algorithms_override'] = bool(args.streamed_checkpoints)
        entry = source / 'supratex/frontend/camera.py' if args.camera_only else ROOT / 'scripts/diagnostics/qwen_streamed_entry.py' if args.streamed_checkpoints else ROOT / 'scripts/diagnostics/qwen_mapped_entry.py' if args.mapped_offload else runtime / 'examples/qwen_image_21/pbr/infer.py'
        report['offload_policy'] = 'native_moge' if args.camera_only else 'checkpoint_chunks_and_meta' if args.streamed_checkpoints else 'original_cpu_views' if args.mapped_offload else 'upstream_cpu_copy'
        owned_sources = [entry, ROOT / 'scripts/diagnostics/supratex-frontend-runtime-lock.txt']
        if args.streamed_checkpoints:
            owned_sources.append(ROOT / 'genie3d_api/materials/checkpoint_streaming.py')
        elif args.mapped_offload:
            owned_sources.append(ROOT / 'genie3d_api/materials/mapped_offload.py')
        report['owned_source_sha256'] = {str(path.relative_to(ROOT)): digest(path) for path in owned_sources}
        command = [str(python), str(entry),
            '--checkpoint', str(weights / 'supra-tex/material/adapter_model.safetensors'),
            '--model-root', str(weights / 'qwen-base'), '--input', str(condition),
            '--output-dir', str(output / 'native'), '--device', 'cuda:0', '--low-vram', '--save-conditions']
        if args.camera_only:
            command = [str(python), str(entry), '--image', str(prepared_rgb),
                       '--model', str(weights / 'moge2/model.pt'), '--resolution-level', '9',
                       '--output', str(output / 'camera.json'), '--device', 'cuda']
        log_path = output / 'inference.log'
        samples = []
        deadline = time.monotonic() + args.timeout
        last_heartbeat, pressured_since = 0, None
        wait_for_headroom()
        with log_path.open('w', encoding='utf-8') as log:
            process = subprocess.Popen(command, cwd=runtime, env=env, stdout=log, stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            owner.assign(process)
            observed = psutil.Process(process.pid)
            while process.poll() is None:
                now = time.monotonic()
                available = psutil.virtual_memory().available
                try:
                    descendants = observed.children(recursive=True)
                    memory_rows = []
                    for member in [observed, *descendants]:
                        try:
                            memory = member.memory_info()
                            memory_rows.append({'pid': member.pid, 'rss': memory.rss,
                                                'private': getattr(memory, 'private', None)})
                        except psutil.NoSuchProcess:
                            pass
                except psutil.NoSuchProcess:
                    break
                tree_rss = sum(row['rss'] for row in memory_rows)
                sample = {'seconds': round(now-started, 2), 'rss': tree_rss,
                          'processes': memory_rows, 'available': available}
                samples.append(sample)
                if now >= deadline:
                    raise TimeoutError('Material frontend deadline reached; owned worker stopped')
                if now - last_heartbeat >= 5:
                    with urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=2) as response:
                        if json.load(response).get('lifecycle_state') != 'IDLE':
                            raise RuntimeError('Application work started; releasing only the experimental worker')
                    print(f"Qwen trained frontend active: {now-started:.0f}s, treeRSS={tree_rss/2**30:.2f}GiB, freeRAM={available/2**30:.2f}GiB", flush=True)
                    last_heartbeat = now
                time.sleep(.25)
        if process.returncode != 0:
            raise RuntimeError(f'Native frontend failed with exit{process.returncode}; see inference.log')
        if args.camera_only:
            native = json.loads((output / 'camera.json').read_text())
            angle, distance = native['camera_angle_x'], native['distance']
            report['checks']['camera_schema'] = (math.isfinite(angle) and 0 < angle < math.pi
                and math.isfinite(distance) and distance > 0 and native['camera_estimator'] == 'MoGe-2'
                and native['moge_resolution_level'] == 9)
            report['mesh_camera_alignment'] = 'not_qualified'
        else:
            native = json.loads((output / 'native/REPORT.json').read_text())
            with Image.open(condition) as image:
                alpha = image.getchannel('A')
            for name in ('albedo', 'mra'):
                with Image.open(output / f'native/{name}.png') as image:
                    report['checks'][f'{name}_schema'] = image.mode == 'RGBA' and image.size == (1024, 1024)
                    report['checks'][f'{name}_coverage'] = ImageChops.difference(image.getchannel('A'), alpha).getbbox() is None
                    if name == 'mra':
                        report['checks']['mra_placeholder'] = image.getchannel('B').getextrema() == (255, 255)
            report['checks']['native_contract'] = (native['status'] == 'complete' and native['checkpoint_step'] == 100000
                and native['config']['resolution'] == 1024 and native['config']['noise_seed'] == 42 and native['low_vram'])
        report['native'] = native
        report['checks']['source_unchanged'] = digest(args.reference) == report['source_sha256']
        report['status'] = 'passed' if all(report['checks'].values()) else 'failed'
    except Exception as error:
        report['status'] = 'resource_blocked' if str(error).startswith('Resource blocked:') else 'failed'
        report['error'] = str(error)
        raise
    finally:
        owner.terminate()
        owner.close()
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.wait(timeout=10)
            report['worker_exit_code'] = process.returncode
        report['elapsed_seconds'] = round(time.monotonic() - started, 3)
        if 'samples' in locals():
            (output / 'memory.json').write_text(json.dumps(samples), encoding='utf-8')
            report['peak_child_rss'] = max((sample['rss'] for sample in samples), default=0)
            report['minimum_available_ram'] = min((sample['available'] for sample in samples), default=0)
        (output / 'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'status': report['status'], 'scope': report['scope']}), flush=True)
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
