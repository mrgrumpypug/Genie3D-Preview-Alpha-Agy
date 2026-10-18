"""Capture current output/Documents in one verified private archive for Drive."""
import hashlib
import json
import os
import shutil
import time
import zipfile
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[2]
    local = Path('C:/Genie3D-recovery-20261017-a')
    drive = Path('G:/My Drive/Genie3D-preservation/recovery-20261017-a')
    destination = local / 'current-output-and-documents.zip'
    records = []
    last = time.monotonic()
    with zipfile.ZipFile(destination, 'x', zipfile.ZIP_DEFLATED, compresslevel=1, allowZip64=True) as archive:
        for group, base in [('output', root / 'output'), ('documents', Path.home() / 'Documents/Genie 3D')]:
            for folder, dirs, files in os.walk(base, followlinks=False):
                dirs[:] = [name for name in dirs if name not in {'__pycache__', '.git', '.pytest_cache'}
                           and not os.path.isjunction(Path(folder) / name)]
                for name in files:
                    path = Path(folder) / name
                    if path.suffix.lower() in {'.pyc', '.pyo'}:
                        continue
                    before = path.stat()
                    member = group + '/' + path.relative_to(base).as_posix()
                    archive.write(path, member)
                    after = path.stat()
                    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                        raise RuntimeError('Source changed during archive: ' + member)
                    records.append(dict(path=member, bytes=before.st_size, mtime_ns=before.st_mtime_ns))
                    if time.monotonic() - last > 20:
                        print(json.dumps(dict(archived_files=len(records), source_bytes=sum(row['bytes'] for row in records))), flush=True)
                        last = time.monotonic()
        archive.writestr('recovery-file-inventory.json', json.dumps(records))
    with zipfile.ZipFile(destination) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError('Archive CRC failed: ' + bad)
    def digest(path):
        with path.open('rb') as reader:
            return hashlib.file_digest(reader, 'sha256').hexdigest()
    checksum = digest(destination)
    mounted = drive / destination.name
    with destination.open('rb') as reader, mounted.open('xb') as writer:
        shutil.copyfileobj(reader, writer, 4*1024**2)
    if digest(mounted) != checksum:
        raise RuntimeError('Mounted Drive archive readback differs')
    report = dict(status='complete', file=destination.name, files=len(records),
                  source_bytes=sum(row['bytes'] for row in records), bytes=destination.stat().st_size,
                  sha256=checksum, crc_verified=True, mounted_drive_readback_verified=True,
                  cloud_server_sync='not established by filesystem readback',
                  skipped='regenerable Python caches and Git metadata',
                  supersedes='Partial object backup attempt retained unchanged under current-user-data')
    serialized = json.dumps(report, indent=2)
    (local / 'current-user-data-archive-verified.json').write_text(serialized, encoding='utf-8')
    (drive / 'current-user-data-archive-verified.json').write_text(serialized, encoding='utf-8')
    print(serialized, flush=True)


if __name__ == '__main__':
    main()
