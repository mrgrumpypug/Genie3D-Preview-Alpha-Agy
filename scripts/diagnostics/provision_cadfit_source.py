"""Fetch only mesh-to-CAD source files, pinned to a resolved upstream commit.

No bundled Hunyuan demo, images, model weights or application dependencies.
"""
from pathlib import Path
import argparse
import hashlib
import json
import urllib.request


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'Genie3D-local-experiment'})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--revision', default='main')
    parser.add_argument('--output', default='output/experiments/cadfit-source')
    args = parser.parse_args()
    root = Path(args.output)
    if (root/'UPSTREAM.json').exists():
        raise SystemExit('Source already provisioned; inspect its recorded revision instead of overwriting it.')
    sha = json.loads(fetch(f'https://api.github.com/repos/ghadinehme/CADFit/commits/{args.revision}'))['sha']
    tree = json.loads(fetch(f'https://api.github.com/repos/ghadinehme/CADFit/git/trees/{sha}'))['tree']
    files = [x['path'] for x in tree if x['type'] == 'blob' and
             (x['path'].endswith('.py') or x['path'] in ('requirements.txt', 'README.md', 'LICENSE'))]
    root.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name in files:
        data = fetch(f'https://raw.githubusercontent.com/ghadinehme/CADFit/{sha}/{name}')
        (root/name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    manifest = dict(repository='https://github.com/ghadinehme/CADFit', revision=sha, files=hashes)
    (root/'UPSTREAM.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps(manifest, indent=2))
