"""Create independent, checksum-verified runtime archives on the named Drive.

These are private recovery archives, not source-control or distribution payloads.
Cloud-server sync must be verified separately from the mounted-drive readback.
"""
import hashlib
import json
import os
import shutil
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = Path('C:/Genie3D-recovery-20261017-a')
DRIVE = Path('G:/My Drive/Genie3D-preservation/recovery-20261017-a')


def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda: f.read(4*1024**2), b''):
            h.update(block)
    return h.hexdigest()


def files_under(relative):
    base = ROOT / relative
    if base.is_file():
        yield base
        return
    for folder, dirs, files in os.walk(base, followlinks=False):
        dirs[:] = [n for n in dirs if n not in {'.git', '__pycache__', '.pytest_cache'}
                   and not os.path.isjunction(Path(folder) / n)]
        for name in files:
            p = Path(folder) / name
            if p.suffix not in {'.pyc', '.pyo'}:
                yield p


def archive(name, roots, *, skip_large_weights=False):
    target = LOCAL / name
    if target.exists() or (DRIVE / name).exists():
        raise RuntimeError('Archive identity already exists: ' + name)
    n = 0
    last = time.monotonic()
    with zipfile.ZipFile(target, 'x', zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as z:
        for relative in roots:
            if not (ROOT / relative).exists():
                raise RuntimeError('Required recovery root missing: ' + relative)
            for p in files_under(relative):
                if skip_large_weights and p.suffix.lower() in {'.safetensors', '.ckpt', '.bin', '.pt', '.pth', '.onnx', '.gguf'} and p.stat().st_size > 16*1024**2:
                    continue
                z.write(p, p.relative_to(ROOT).as_posix())
                n += 1
                if time.monotonic() - last > 20:
                    print(name, 'archived files:', n, flush=True)
                    last = time.monotonic()
    # Reading every member checks ZIP CRCs before delivery.
    with zipfile.ZipFile(target) as z:
        bad = z.testzip()
        if bad is not None:
            raise RuntimeError('Runtime archive CRC failed: ' + bad)
    checksum = digest(target)
    destination = DRIVE / name
    with target.open('rb') as f, destination.open('xb') as out:
        shutil.copyfileobj(f, out, 4*1024**2)
    if digest(destination) != checksum:
        raise RuntimeError('Mounted Drive archive readback differs')
    report = dict(file=name, entries=n, bytes=target.stat().st_size, sha256=checksum,
                  archive_crc_verified=True, mounted_drive_readback_verified=True,
                  cloud_server_sync='not established by filesystem readback')
    (DRIVE / (name+'.verified.json')).write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report), flush=True)
    return report


def main():
    reports = []
    reports.append(archive('recovered-python-runtime.zip', ['venv']))
    reports.append(archive('recovered-native-vendor-node-and-settings.zip', [
        'Hunyuan3D', 'models/DepthAnythingV3', 'models/DepthAnythingV2',
        'models/TripoSR', 'models/runtime', 'models/vggt-omega', 'bin',
        'genie3d-app/node_modules', 'models/manifests', 'config.json'], skip_large_weights=True))
    reports.append(archive('recovered-segmentation-caches.zip', [
        'genie3d_api/models', 'models/sam2']))
    reports.append(archive('recovered-model-configs.zip', [
        'models/weights', 'Hunyuan3D-weights'], skip_large_weights=True))
    (DRIVE / 'recovered-runtime-archives.json').write_text(
        json.dumps(dict(status='complete', archives=reports), indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
