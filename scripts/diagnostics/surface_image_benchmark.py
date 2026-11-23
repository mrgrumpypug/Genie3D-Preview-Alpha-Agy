"""Fresh, serial production /generate trials; no mocked inference or source repair.

Outputs stay local. Resource readings are sampled, not allocator-exact peaks.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time

import psutil
import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CASES = [('panda', 'Rounded panda figurine', '97f060b5_input.png'),
         ('car', 'Hard-surface Lancia car', '08b01411_input.png')]
SETTINGS = dict(generate_texture=False, advanced_pbr=False, semantic_materials=False,
                cadfit=False, surface_finish=True,
                surface_finish_options=json.dumps(dict(version=1, strength=.3, detail=.75)),
                steps=40, guidance=7.5, octree_res=256, model_version='2.1',
                bas_relief=False, mesh_upscale=False)


def digest(path):
    return hashlib.file_digest(Path(path).open('rb'), 'sha256').hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2), encoding='utf-8')


class Monitor:
    def __init__(self, pid, path):
        self.pid, self.path = pid, path
        self.stop = threading.Event()
        self.samples = []
        self.thread = threading.Thread(target=self.run, daemon=True)

    def run(self):
        with self.path.open('w', encoding='utf-8') as handle:
            while not self.stop.is_set():
                sample = dict(timestamp=time.time(), available_ram_bytes=psutil.virtual_memory().available)
                try:
                    parent = psutil.Process(self.pid)
                    processes = [parent, *parent.children(recursive=True)]
                    rss, private, pids = 0, 0, []
                    for process in processes:
                        try:
                            info = process.memory_info()
                            rss += info.rss
                            private += getattr(info, 'private', info.vms)
                            pids.append(process.pid)
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                    sample.update(api_tree_rss_bytes=rss, api_tree_private_bytes=private, pids=pids)
                    gpu = subprocess.check_output(['nvidia-smi',
                        '--query-gpu=memory.used,utilization.gpu', '--format=csv,noheader,nounits'],
                        text=True, timeout=5, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                    memory, utilization = gpu.strip().split(',')
                    sample.update(system_gpu_used_mib=int(memory), system_gpu_utilization_percent=int(utilization))
                except Exception as error:
                    sample['sampling_error'] = str(error)
                self.samples.append(sample)
                handle.write(json.dumps(sample) + '\n'); handle.flush()
                self.stop.wait(1)

    def summary(self):
        values = lambda key: [x[key] for x in self.samples if key in x]
        return dict(samples=len(self.samples), interval='1 second plus query overhead',
                    minimum_available_ram_bytes=min(values('available_ram_bytes')),
                    peak_api_tree_rss_bytes=max(values('api_tree_rss_bytes'), default=None),
                    peak_api_tree_private_bytes=max(values('api_tree_private_bytes'), default=None),
                    peak_system_gpu_used_mib=max(values('system_gpu_used_mib'), default=None),
                    first=self.samples[0], last=self.samples[-1],
                    caveat='API tree includes resident baseline; summed RSS can count shared pages twice. Private commit is not resident RAM. System GPU includes desktop. Sampled peaks are lower bounds.')


def trial(base, pid, output, name, title, source):
    folder = output / name
    folder.mkdir()
    shutil.copyfile(ROOT / 'output' / source, folder / 'input.png')
    image = Image.open(folder / 'input.png').convert('RGBA')
    report = dict(object=title, input_sha256=digest(folder / 'input.png'),
                  input_pixels=list(image.size), input_alpha_extrema=image.getchannel('A').getextrema(),
                  settings=SETTINGS, inference_seed='unspecified: production single-image API has no seed field',
                  status='running', started_utc=datetime.now(timezone.utc).isoformat())
    write(folder / 'report.json', report)
    monitor = Monitor(pid, folder / 'resources.jsonl')
    monitor.thread.start()
    started, job, completed = time.perf_counter(), None, False
    try:
        with (folder / 'input.png').open('rb') as image_file:
            response = requests.post(base + '/generate', data=SETTINGS,
                                     files={'image': ('input.png', image_file, 'image/png')}, timeout=120)
        response.raise_for_status()
        job = response.json()['job_id']; report['job_id'] = job
        write(folder / 'report.json', report)
        print(json.dumps(dict(case=name, job=job, status='submitted')), flush=True)
        with (folder / 'events.jsonl').open('w', encoding='utf-8') as events:
            with requests.get(base + '/status/' + job, stream=True, timeout=(10, 90)) as stream:
                stream.raise_for_status()
                for raw in stream.iter_lines(chunk_size=1):
                    if not raw.startswith(b'data: '):
                        continue
                    payload = json.loads(raw[6:])
                    elapsed = time.perf_counter() - started
                    events.write(json.dumps(dict(elapsed_seconds=elapsed, **payload)) + '\n'); events.flush()
                    if payload.get('log'):
                        print(f'[{name} {elapsed:.1f}s] {payload["log"].strip()}', flush=True)
                    if payload.get('done'):
                        completed = True
                        report['final_event'] = payload
                        if payload.get('error'):
                            raise RuntimeError(payload['error'])
                        break
                    if elapsed > 3600:
                        raise TimeoutError('Production generation exceeded one-hour trial budget')
        if not completed:
            raise RuntimeError('Status stream ended without completion')
        download = requests.get(base + '/download/' + job, timeout=120)
        download.raise_for_status(); (folder / 'delivered.glb').write_bytes(download.content)
        source_dir = ROOT / 'output' / (job + '-surface')
        if source_dir.exists():
            shutil.copytree(source_dir, folder / 'surface')
        else:
            raise RuntimeError('Production Surface finish artifacts missing')
        for source_name, target in [('_debug_hunyuan_in.png', 'generator-input.png'),
                                    ('_debug_hunyuan_in_composite.png', 'generator-input-white.png')]:
            if (ROOT / 'output' / source_name).is_file():
                shutil.copyfile(ROOT / 'output' / source_name, folder / target)
        report.update(status='generated', delivered_sha256=digest(folder / 'delivered.glb'),
                      surface=report['final_event']['surface_report'])
    except Exception as error:
        report.update(status='failed', error=str(error))
        if job and not completed:
            cancellation = requests.post(base + '/jobs/' + job + '/cancel', timeout=15)
            report['cancel_response'] = cancellation.status_code
            # Do not admit the next job until cancellation and cleanup have actually finished.
            with requests.get(base + '/status/' + job, stream=True, timeout=(10, 120)) as stream:
                for raw in stream.iter_lines(chunk_size=1):
                    if raw.startswith(b'data: ') and json.loads(raw[6:]).get('done'):
                        break
    finally:
        time.sleep(3)  # short settled ownership-release sample
        monitor.stop.set(); monitor.thread.join(10)
        report.update(elapsed_seconds=time.perf_counter()-started, resources=monitor.summary())
        write(folder / 'report.json', report)
    print(json.dumps(dict(case=name, status=report['status'], seconds=report['elapsed_seconds'],
                         surface=report.get('surface', {}).get('accepted'), error=report.get('error'))), flush=True)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    parser.add_argument('--base', default='http://127.0.0.1:8765')
    args = parser.parse_args()
    output = Path(args.output).resolve(); output.mkdir(parents=True, exist_ok=False)
    health = requests.get(args.base + '/health', timeout=10).json()
    if health.get('lifecycle_state') != 'IDLE':
        raise RuntimeError('Production API must be idle before measured trials')
    listeners = [c for c in psutil.net_connections(kind='tcp')
                 if c.status == psutil.CONN_LISTEN and c.laddr.port == 8765]
    if len({c.pid for c in listeners}) != 1:
        raise RuntimeError('Cannot attribute production API process')
    pid = listeners[0].pid
    environment = dict(started_utc=datetime.now(timezone.utc).isoformat(), api_pid=pid, health=health,
                       gpu=subprocess.check_output(['nvidia-smi', '--query-gpu=name,memory.total,driver_version',
                           '--format=csv'], text=True), physical_ram_bytes=psutil.virtual_memory().total,
                       method='Fresh production /generate serial, no cached meshes, no synthetic inference',
                       source_sha256={str(p): digest(ROOT/p) for p in [
                           Path('genie3d_api/gen_runner.py'), Path('genie3d_api/surfaces/reconstruction.py'),
                           Path('genie3d_api/surfaces/document.py'), Path('genie3d_api/surfaces/finish.py')]})
    write(output / 'environment.json', environment)
    results = []
    for name, title, source in CASES:
        results.append(trial(args.base, pid, output, name, title, source))
        write(output / 'runs.json', results)
    print(json.dumps(dict(status='finished', cases=len(results), output=str(output))), flush=True)
