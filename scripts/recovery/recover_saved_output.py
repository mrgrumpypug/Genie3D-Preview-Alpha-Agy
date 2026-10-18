"""Recover old configured output without replacing any current output file."""
import hashlib
import json
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = Path('G:/My Drive/Genie3D-preservation/full-alpha-20261014-b')
RECOVERY = Path('C:/Genie3D-recovery-20261017-a')


def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda: f.read(4*1024**2), b''):
            h.update(block)
    return h.hexdigest()


def main():
    local_by_hash = {}
    records = []
    for line in (BASE / 'files.jsonl').open(encoding='utf-8'):
        x = json.loads(line)
        if x['set'] == 'workspace-output':
            local_by_hash.setdefault(x['sha256'], ROOT / 'output' / x['relative_path'])
        elif x['set'] == 'configured-output':
            records.append(x)
    stage = RECOVERY / 'configured-output'
    stage.mkdir(exist_ok=False)

    def recover(x):
        target = stage / x['relative_path']
        if '..' in Path(x['relative_path']).parts or Path(x['relative_path']).is_absolute():
            raise RuntimeError('Unsafe output path')
        candidates = [local_by_hash.get(x['sha256']),
            Path('G:/My Drive/Genie3D-preservation/primary-pipeline-20261014-a/configured-output') / x['relative_path'],
            BASE / x['object']]
        source = next((p for p in candidates if p is not None and p.is_file()
            and p.stat().st_size == x['bytes'] and digest(p) == x['sha256']), None)
        if source is None:
            return dict(path=x['relative_path'], status='missing', sha256=x['sha256'])
        target.parent.mkdir(parents=True, exist_ok=True)
        with source.open('rb') as f, target.open('xb') as out:
            shutil.copyfileobj(f, out, 4*1024**2)
        if digest(target) != x['sha256']:
            raise RuntimeError('Recovered output checksum mismatch')
        installed = ROOT / 'output' / x['relative_path']
        if installed.exists():
            state = 'already_present' if digest(installed) == x['sha256'] else 'newer_current_retained'
        else:
            installed.parent.mkdir(parents=True, exist_ok=True)
            with target.open('rb') as f, installed.open('xb') as out:
                shutil.copyfileobj(f, out, 4*1024**2)
            if digest(installed) != x['sha256']:
                raise RuntimeError('Installed output checksum mismatch')
            state = 'recovered'
        return dict(path=x['relative_path'], status=state, sha256=x['sha256'])

    results = []
    with (RECOVERY / 'saved-output-recovery.jsonl').open('x', encoding='utf-8') as log:
        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = [pool.submit(recover, x) for x in records]
            for f in as_completed(futures):
                x = f.result()
                results.append(x)
                log.write(json.dumps(x)+'\n')
                if len(results) % 100 == 0:
                    log.flush()
                    print('Output records completed:', len(results), '/', len(records), flush=True)
    counts = {s: sum(x['status'] == s for x in results) for s in {x['status'] for x in results}}
    (RECOVERY / 'saved-output-recovery-summary.json').write_text(json.dumps(counts, indent=2))
    print(json.dumps(counts), flush=True)


if __name__ == '__main__':
    main()
