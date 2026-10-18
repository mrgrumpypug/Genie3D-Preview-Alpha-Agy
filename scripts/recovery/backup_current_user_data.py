"""Preserve current local outputs and Documents projects as verified Drive objects."""
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECOVERY = Path('C:/Genie3D-recovery-20261017-a')
DESTINATION = Path('G:/My Drive/Genie3D-preservation/recovery-20261017-a/current-user-data')


def main():
    objects = DESTINATION / 'objects'
    objects.mkdir(parents=True, exist_ok=False)
    original_objects = Path('G:/My Drive/Genie3D-preservation/full-alpha-20261014-b/objects')
    available = {p.name for p in original_objects.iterdir()}
    jobs = []
    for group, root in [('output', ROOT / 'output'),
                        ('documents', Path.home() / 'Documents/Genie 3D')]:
        for folder, dirs, names in os.walk(root, followlinks=False):
            dirs[:] = [n for n in dirs if n not in {'__pycache__', '.git', '.pytest_cache'}
                       and not os.path.isjunction(Path(folder) / n)]
            for name in names:
                source = Path(folder) / name
                if source.suffix.lower() not in {'.pyc', '.pyo'}:
                    jobs.append((group, root, source))

    def preserve(job):
        group, root, source = job
        before = source.stat()
        with source.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        if digest in available:
            target = original_objects / digest
            reference = 'full-alpha-20261014-b/objects/' + digest
            # Previous backup summaries are insufficient: check this object now.
            with target.open('rb') as f:
                valid = hashlib.file_digest(f, 'sha256').hexdigest() == digest
        else:
            valid = False
        if not valid:
            target = objects / digest
            try:
                with source.open('rb') as reader, target.open('xb') as writer:
                    while block := reader.read(4 * 1024**2):
                        writer.write(block)
            except FileExistsError:
                # Duplicate content may be concurrently published by another task.
                # Its owner completes verification before the final manifest.
                return dict(group=group, path=source.relative_to(root).as_posix(),
                            bytes=before.st_size, sha256=digest,
                            object='recovery-20261017-a/current-user-data/objects/' + digest,
                            status='duplicate_pending_final_verification')
            with target.open('rb') as f:
                if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                    raise RuntimeError('Drive copy failed SHA verification')
            reference = 'recovery-20261017-a/current-user-data/objects/' + digest
        after = source.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise RuntimeError('User file changed while snapshotting: ' + group + '/' + source.name)
        return dict(group=group, path=source.relative_to(root).as_posix(),
                    bytes=before.st_size, sha256=digest, object=reference, status='verified')

    records = []
    failures = []
    with (RECOVERY / 'current-user-data-files.jsonl').open('x', encoding='utf-8') as journal:
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(preserve, job) for job in jobs]
            for future in as_completed(futures):
                try:
                    row = future.result()
                    records.append(row)
                    journal.write(json.dumps(row) + '\n')
                except Exception as error:
                    failures.append(str(error))
                if (len(records) + len(failures)) % 500 == 0:
                    journal.flush()
                    print(json.dumps(dict(processed=len(records)+len(failures), total=len(jobs), failures=len(failures))), flush=True)
    # All producers have completed. Verify shared objects once more where their
    # first observer raced with a writer; incomplete objects cannot count as saved.
    for row in records:
        if row['status'] == 'duplicate_pending_final_verification':
            target = objects / row['sha256']
            with target.open('rb') as f:
                if hashlib.file_digest(f, 'sha256').hexdigest() != row['sha256']:
                    raise RuntimeError('Duplicate object incomplete')
            row['status'] = 'verified'
    manifest = dict(status='complete' if not failures else 'incomplete', files=records,
                    failures=failures, skipped='regenerable Python caches and Git metadata',
                    mounted_drive_readback_verified=True,
                    cloud_server_sync='not established by filesystem readback')
    serialized = json.dumps(manifest, indent=2)
    (RECOVERY / 'current-user-data-manifest.json').write_text(serialized, encoding='utf-8')
    with (DESTINATION / 'manifest.json').open('x', encoding='utf-8') as f:
        f.write(serialized)
    print(json.dumps(dict(status=manifest['status'], files=len(records), failures=failures)), flush=True)


if __name__ == '__main__':
    main()
