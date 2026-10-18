"""Read-only storage/path audit. Never follow links or remove files."""
import argparse
import json
import os
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def inventory(root):
    groups = defaultdict(lambda: {'bytes': 0, 'files': 0})
    links, errors = [], []
    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    path = Path(entry.path)
                    relative = path.relative_to(root)
                    try:
                        if entry.is_symlink() or path.is_junction():
                            links.append({'path': str(relative), 'target': os.readlink(path)})
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            pending.append(path)
                        elif entry.is_file(follow_symlinks=False):
                            # Two levels explain models/build/staging without listing private media.
                            key = '/'.join(relative.parts[:2] if len(relative.parts) > 2 else relative.parts[:1])
                            groups[key]['bytes'] += entry.stat(follow_symlinks=False).st_size
                            groups[key]['files'] += 1
                    except OSError as exc:
                        errors.append({'path': str(relative), 'error': type(exc).__name__})
        except OSError as exc:
            errors.append({'path': str(directory.relative_to(root)), 'error': type(exc).__name__})
    return {'root': str(root), 'logical_bytes': sum(g['bytes'] for g in groups.values()),
            'groups': dict(sorted(groups.items(), key=lambda p: -p[1]['bytes'])),
            'links': links, 'errors': errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = inventory(ROOT)
    config = json.loads((ROOT / 'config.json').read_text(encoding='utf-8')) if (ROOT / 'config.json').exists() else {}
    report['configured_paths'] = {}
    for key in ('hunyuan3d_path', 'weights_path', 'output_dir', 'depth_anything3_path'):
        if key not in config:
            continue
        path = Path(config[key])
        path = path if path.is_absolute() else ROOT / path
        report['configured_paths'][key] = {'exists': path.exists(), 'inside_workspace': path.resolve().is_relative_to(ROOT), 'path': str(path)}
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    report['tracked_large_files'] = [{'path': name, 'bytes': (ROOT / name).stat().st_size}
                                     for name in tracked if name and (ROOT / name).is_file() and (ROOT / name).stat().st_size > 50 * 1024**2]
    report['git_common_dir'] = subprocess.check_output(['git', 'rev-parse', '--git-common-dir'], cwd=ROOT, text=True).strip()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('logical_bytes', 'configured_paths', 'tracked_large_files', 'git_common_dir')}, indent=2))
    print('links:', len(report['links']), 'errors:', len(report['errors']))
    for name, group in list(report['groups'].items())[:25]:
        print(f"{group['bytes'] / 1024**3:8.2f} GiB  {name}")


if __name__ == '__main__':
    main()
