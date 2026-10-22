"""Small real batch qualification with fresh synthetic inputs and measured memory.

Never lowers admission guards. A resource-blocked run records that limitation
and exits nonzero. --qualify only records actually concurrent successful runs.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from genie3d_api.batch_scheduler import BatchScheduler, capacity, profile_key
from genie3d_api.batch_store import BatchStore, atomic_json
from genie3d_api.hardware_arbiter import memory_snapshot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mode', choices=['tandem', 'parallel'], default='tandem')
    parser.add_argument('--steps', type=int, default=10)
    parser.add_argument('--resolution', type=int, default=128)
    parser.add_argument('--minutes', type=float, default=30)
    parser.add_argument('--qualify', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    # Never run this diagnostic over an app-owned generation on the default API.
    try:
        with urllib.request.urlopen('http://127.0.0.1:8765/health', timeout=3) as response:
            health = json.load(response)
        if health.get('lifecycle_state') != 'IDLE':
            raise RuntimeError('The application is already generating. No diagnostic model was started.')
    except urllib.error.URLError:
        health = {'status': 'not_running'}
    settings = dict(steps=args.steps, guidance=5., octree_res=args.resolution, cadfit=False,
                    generate_texture=False, concept_model='flux2-klein-4b')
    snap = memory_snapshot()
    report = dict(real_inference=True, mode=args.mode, settings=settings, hardware=snap, app_health=health,
                  capacity=capacity(settings, 'images', snap), source_profile=profile_key(settings, 'images', snap), passed=False)
    store = BatchStore(args.output / 'Groups')
    group = store.create('Real batch smoke', 'images', settings, args.mode, 2 if args.mode == 'parallel' else 1, args.mode == 'parallel')
    identity = group['id']
    from PIL import Image, ImageDraw
    for index in range(2):
        image = Image.new('RGBA', (384, 384), (255, 255, 255, 0))
        draw = ImageDraw.Draw(image)
        draw.polygon([(80, 128), (205, 65), (310, 125), (190, 190)], fill=(225, 146, 50, 255))
        draw.polygon([(80, 128), (190, 190), (190, 315), (80, 252)], fill=(175, 77, 32, 255))
        draw.polygon([(190, 190), (310, 125), (310, 248), (190, 315)], fill=(232, 106, 42, 255))
        path = store.folder(identity) / f'fixture-{index}.png'
        image.save(path)
        store.add(identity, name=f'Block {index + 1}', kind='image', source=path.name)
    scheduler = BatchScheduler(store)
    started = time.monotonic()
    minimum_ram = snap['ram_free_mb']
    minimum_vram = min((d['free_mb'] for d in snap['devices']), default=0)
    max_running = 0
    peak_tree_rss = 0
    last = None
    waiting_since = None
    try:
        if args.mode == 'parallel' and report['capacity']['estimated_capacity'] < 2:
            report['blocked'] = 'Live RAM/VRAM cannot admit two workers; real concurrent inference was not started.'
            print(json.dumps({'blocked': report['blocked'], 'report': str(args.output / 'report.json')}), flush=True)
            return 2
        scheduler.start(identity)
        import psutil
        process = psutil.Process()
        while time.monotonic() - started < args.minutes * 60:
            state = store.summary(identity)
            current = memory_snapshot()
            minimum_ram = min(minimum_ram, current['ram_free_mb'])
            minimum_vram = min(minimum_vram, min((d['free_mb'] for d in current['devices']), default=0))
            try:
                peak_tree_rss = max(peak_tree_rss, sum(p.memory_info().rss for p in [process, *process.children(recursive=True)] if p.is_running()))
            except psutil.Error:
                pass
            max_running = max(max_running, state['counts'].get('RUNNING', 0))
            status = (state['status'], state['counts'], state['message'])
            if status != last:
                print(json.dumps({'elapsed': round(time.monotonic() - started, 1), 'status': status}), flush=True)
                last = status
            if state['status'] == 'COMPLETED':
                report['passed'] = state['counts'].get('SUCCEEDED') == 2 and (args.mode != 'parallel' or max_running >= 2)
                break
            if state['status'] == 'WAITING' and not state['counts'].get('RUNNING'):
                waiting_since = waiting_since or time.monotonic()
                if time.monotonic() - waiting_since > 12:
                    report['blocked'] = state['message']
                    break
            else:
                waiting_since = None
            time.sleep(1)
        else:
            report['timeout'] = True
    finally:
        scheduler.close()
        report.update(batch_id=identity, elapsed_seconds=time.monotonic()-started, max_concurrent_items=max_running,
                      peak_tree_rss_bytes=peak_tree_rss, minimum_free_ram_mb=minimum_ram, minimum_free_vram_mb=minimum_vram,
                      group=store.summary(identity), items=store.page(identity))
        atomic_json(args.output / 'report.json', report)
    if args.qualify and args.mode == 'parallel' and report['passed'] and max_running >= 2 and minimum_ram >= 2048 and minimum_vram >= 512:
        from genie3d_api.batch_scheduler import get_manager
        path = get_manager().store.root / 'parallel-profiles.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        profiles = json.loads(path.read_text()) if path.exists() else {}
        profiles[profile_key(settings, 'images', snap)] = dict(real_inference=True, passed=True, workers=max_running,
                                                             report=str((args.output / 'report.json').resolve()))
        atomic_json(path, profiles)
    print(json.dumps({'report': str(args.output / 'report.json'), 'passed': report['passed']}), flush=True)
    return 0 if report['passed'] else 2


if __name__ == '__main__':
    sys.exit(main())
