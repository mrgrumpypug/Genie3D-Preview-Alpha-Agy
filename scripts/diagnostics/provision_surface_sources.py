"""Provision immutable, attributed surface-reconstruction sources; never run upstream code."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import urllib.request
import zipfile

REPOSITORIES = {
    'truck': ('ricosjp/truck', '55548a27de0af3e87cceeb677b809aa110a87028'),
    'quadfit': ('salvipeter/quadfit', 'a886dacb1b56d46b6d949418d012b0689d8498ec'),
    'libgeom': ('salvipeter/libgeom', None),
    'jet-wrapper': ('salvipeter/jet-wrapper', None),
    'bezier-extractions': ('salvipeter/bezier-extractions', None),
    'bspline-connect': ('salvipeter/bspline-connect', None),
    'instant-meshes': ('wjakob/instant-meshes', '7b3160864a2e1025af498c84cfed91cbfb613698'),
    'cadcraft': ('storytold/cadcraft', 'a655cee0c1399ca1629675605074897e2cb6850e'),
    'eigen': ('eigenteam/eigen-git-mirror', None),
}


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={'User-Agent': 'Genie3D-surface-qualification'})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(64 * 1024**2 + 1)
    if len(data) > 64 * 1024**2:
        raise ValueError('Upstream archive exceeds bounded source download size')
    return data


def provision(name: str, destination: Path) -> dict:
    repository, pinned = REPOSITORIES[name]
    root = destination / name
    if root.exists():
        marker = root / 'UPSTREAM.json'
        if not marker.is_file():
            raise ValueError(f'Incomplete source directory retained: {root}; use a fresh output directory')
        record = json.loads(marker.read_text(encoding='utf-8'))
        if record['repository'] != repository or pinned and record['revision'] != pinned:
            raise ValueError('Existing upstream identity differs')
        for filename, digest in record['files'].items():
            if hashlib.sha256((root / filename).read_bytes()).hexdigest() != digest:
                raise ValueError(f'Upstream source changed: {name}/{filename}')
        return record
    revision = pinned or json.loads(fetch(f'https://api.github.com/repos/{repository}/commits/HEAD'))['sha']
    archive = fetch(f'https://codeload.github.com/{repository}/zip/{revision}')
    hashes = {}
    with zipfile.ZipFile(io.BytesIO(archive)) as source:
        entries = source.infolist()
        if sum(item.file_size for item in entries) > 256 * 1024**2 or len(entries) > 20_000:
            raise ValueError('Upstream expanded source is too large')
        root.mkdir(parents=True, exist_ok=False)
        for item in entries:
            path = PurePosixPath(item.filename)
            if item.is_dir():
                continue
            if path.is_absolute() or '..' in path.parts or len(path.parts) < 2 or (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('Unsafe upstream archive member')
            relative = Path(*path.parts[1:])
            target = root / relative
            if not target.resolve().is_relative_to(root.resolve()):
                raise ValueError('Upstream member escapes source directory')
            target.parent.mkdir(parents=True, exist_ok=True)
            data = source.read(item)
            target.write_bytes(data)
            hashes[relative.as_posix()] = hashlib.sha256(data).hexdigest()
    record = {'repository': repository, 'revision': revision,
              'archive_sha256': hashlib.sha256(archive).hexdigest(), 'files': hashes}
    (root / 'UPSTREAM.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    return record


def instant_binary(destination: Path):
    root=destination.parent/'instant-meshes-binary-v1'
    digest='f1fe5b5f56d1002ae61dbd76a3fd646229fc1fe15322e7a3744f8ce442c76b2d'
    executable=root/'Instant Meshes.exe'
    if executable.is_file():
        if hashlib.sha256(executable.read_bytes()).hexdigest()!=digest:raise ValueError('Instant Meshes binary changed')
        return
    url='https://instant-meshes.s3.eu-central-1.amazonaws.com/Release/instant-meshes-windows.zip'
    data=fetch(url)
    if hashlib.sha256(data).hexdigest()!='c9f6217e83ea90f98a8cd54cf82dac88420df20cf197e7a4ef2bef81c5ae068d':
        raise ValueError('Pinned Instant Meshes archive changed')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        content=archive.read('Instant Meshes.exe')
    if hashlib.sha256(content).hexdigest()!=digest:raise ValueError('Pinned Instant Meshes executable changed')
    root.mkdir(parents=True,exist_ok=False)
    executable.write_bytes(content)
    (root/'UPSTREAM.json').write_text(json.dumps({'url':url,'archive_sha256':hashlib.sha256(data).hexdigest(),
        'files':{'Instant Meshes.exe':digest},'source_revision':'not embedded in the published binary; independently qualified'},indent=2),encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='output/experiments/surface-sources-v1')
    parser.add_argument('--components', nargs='+', choices=list(REPOSITORIES), default=list(REPOSITORIES))
    parser.add_argument('--instant-binary',action='store_true')
    args = parser.parse_args()
    destination = Path(args.output).resolve()
    for name in args.components:
        info = provision(name, destination)
        print(json.dumps({'component': name, 'revision': info['revision'], 'files': len(info['files'])}), flush=True)
    if args.instant_binary:instant_binary(destination)
