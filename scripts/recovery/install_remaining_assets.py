"""Publish sealed recovery assets only where the independent tree has no file."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECOVERY = Path('C:/Genie3D-recovery-20261017-a')


def main():
    expected = {}
    for line in (RECOVERY / 'extraction-verified.jsonl').open(encoding='utf-8'):
        row = json.loads(line)
        expected[(row['set'], row['path'])] = row
    reports = []
    for name, destination in [('external-models', ROOT / 'models'),
                              ('hunyuan-weights', ROOT / 'Hunyuan3D-weights')]:
        source = RECOVERY / 'dependencies' / name
        for path in sorted(source.rglob('*')):
            if not path.is_file():
                continue
            relative = path.relative_to(source)
            target = destination / relative
            row = expected.get((name, relative.as_posix()))
            if not row:
                raise RuntimeError('No original digest for staged file: ' + str(relative))
            if relative.parts[0] == 'manifests' and not target.exists():
                # The user's current Git source owns the active model catalog.
                # Older optional entries stay in recovery staging for inspection.
                state = 'preserved_older_optional_manifest'
            elif target.exists():
                state = 'retained_existing'
            else:
                # Normal extraction already hashes source and destination. Missing
                # objects repaired separately must match their original digest here.
                if row['status'] != 'verified' or path.stat().st_size != row['bytes']:
                    with path.open('rb') as reader:
                        if hashlib.file_digest(reader, 'sha256').hexdigest() != row['sha256']:
                            raise RuntimeError('Staged repair digest differs: ' + str(relative))
                if not target.resolve().is_relative_to(destination.resolve()):
                    raise RuntimeError('Target escapes intended dependency root')
                target.parent.mkdir(parents=True, exist_ok=True)
                # Windows rename is exclusive; it cannot overwrite an existing file.
                path.rename(target)
                state = 'installed_verified'
            reports.append(dict(set=name, path=relative.as_posix(), status=state,
                                original_sha256=row['sha256']))
    report = dict(status='complete', files=reports,
                  existing_files_overwritten=0,
                  source_and_weight_hashes='sealed extraction journal; repaired objects rehashed')
    (RECOVERY / 'remaining-assets-installed.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(dict(installed=sum(r['status']=='installed_verified' for r in reports),
                         retained=sum(r['status']=='retained_existing' for r in reports),
                         overwritten=0)))


if __name__ == '__main__':
    main()
