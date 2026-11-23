"""Real HTTP disconnect -> owned local text process exit. Never starts image/3D jobs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time

import httpx
import psutil


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--api-pid', type=int, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    owner = psutil.Process(args.api_pid)
    assert 'genie3d_api.desktop_runtime' in ' '.join(owner.cmdline())
    def children():
        result = []
        for child in owner.children():
            try:
                if child.name() == 'llama-server.exe': result.append(child.pid)
            except psutil.NoSuchProcess:
                pass
        return result
    assert not children(), 'A planner request is already active; diagnostic not started.'
    def request():
        try:
            response = httpx.post('http://127.0.0.1:8765/batches/prompt-planner/plan',
                                  json={'prompt': '20 different oak trees', 'count': 20, 'seed': 3131}, timeout=8)
            raise AssertionError(f'Expected disconnect, received {response.status_code}.')
        except httpx.ReadTimeout:
            return 'client_disconnected'
    seen = set(); started = time.monotonic()
    with ThreadPoolExecutor() as pool:
        future = pool.submit(request)
        while not future.done():
            seen.update(children()); time.sleep(.1)
        outcome = future.result()
    for pid in seen:
        try:
            psutil.Process(pid).wait(timeout=5)
        except psutil.NoSuchProcess:
            pass
    assert seen and not children(), {'seen': list(seen), 'remaining': children()}
    health = httpx.get('http://127.0.0.1:8765/health', timeout=5).json()
    assert health['status'] == 'ok'
    record = {'status': 'passed', 'result': outcome, 'seconds': time.monotonic() - started,
              'observed_owned_pids': list(seen), 'remaining_owned_pids': children(), 'api_health': health['status']}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2))
    print(json.dumps(record), flush=True)


if __name__ == '__main__': main()
