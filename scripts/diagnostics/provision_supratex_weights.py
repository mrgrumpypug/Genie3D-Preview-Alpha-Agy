"""Download pinned official SUPRA completion/VAE artifacts with hash receipts.

Does not install packages, execute models, change the app, or reboot Windows.
An interrupted .partial is resumed only if the server honors its byte range.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import time
import urllib.request

SOURCES = (
    ('supra3d/supra-tex', '1bc02eb969a8ed0f1418c2bbe1e409a8481f834c', 'supra-tex',
     ('completion/config.json', 'completion/partial_normalization.json',
      'completion/denoiser_step0030000.safetensors', 'completion/LICENSE',
      'material/adapter_config.json', 'material/adapter_model.safetensors',
      'material/LICENSE', 'material/Notice', 'pipeline.json')),
    ('microsoft/TRELLIS.2-4B', 'af44b45f2e35a493886929c6d786e563ec68364d', 'trellis',
     tuple(f'ckpts/{stem}.{suffix}' for stem in (
         'shape_enc_next_dc_f16c32_fp16', 'tex_enc_next_dc_f16c32_fp16',
         'shape_dec_next_dc_f16c32_fp16', 'tex_dec_next_dc_f16c32_fp16')
           for suffix in ('json', 'safetensors'))),
)


def digest_file(path, algorithm='sha256'):
    digest = hashlib.new(algorithm)
    with path.open('rb') as source:
        while chunk := source.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('models/weights/supratex-upstream'))
    component = parser.add_mutually_exclusive_group()
    component.add_argument('--qwen-only', action='store_true', help='Prepare the pinned Qwen base required by learned 2D PBR')
    component.add_argument('--moge-only', action='store_true', help='Prepare the pinned MoGe-2 camera estimator')
    args = parser.parse_args()
    root = args.root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    receipt_path = root / ('moge-artifacts.json' if args.moge_only else 'qwen-artifacts.json' if args.qwen_only else 'artifacts.json')
    receipts = json.loads(receipt_path.read_text()) if receipt_path.exists() else {'files': []}
    sources = (('Ruicheng/moge-2-vitl-normal', 'cb0e8bbd6b1e243589717c78e750b1ba4c093acf', 'moge2', None),) if args.moge_only else (('Qwen/Qwen-Image-2.1', 'd26bb61231c349cf6b7896fa83353113880e1ba3', 'qwen-base', None),) if args.qwen_only else SOURCES
    for repo, revision, folder, names in sources:
        api = f'https://huggingface.co/api/models/{repo}/revision/{revision}?blobs=true'
        with urllib.request.urlopen(api, timeout=30) as source:
            metadata = json.load(source)
        entries = {entry['rfilename']: entry for entry in metadata['siblings']}
        if names is None:
            names = tuple(name for name in entries if name.split('/')[0] in ('processor', 'vae', 'text_encoder', 'transformer') or args.moge_only and name == 'model.pt'
                          or name.startswith('LICENSE') or name == 'README.md')
        for name in names:
            entry = entries[name]
            target = root / folder / name
            expected = entry.get('lfs', {}).get('sha256')
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                partial = target.with_suffix(target.suffix + '.partial')
                offset = partial.stat().st_size if partial.exists() else 0
                url = f'https://huggingface.co/{repo}/resolve/{revision}/{name}?download=true&request={time.time_ns()}'
                request = urllib.request.Request(url, headers={'Range': f'bytes={offset}-'} if offset else {})
                with urllib.request.urlopen(request, timeout=60) as source:
                    if offset and source.status != 206:
                        raise RuntimeError(f'Server did not honor resume for {target}; partial retained')
                    received, last = offset, time.monotonic()
                    with partial.open('ab' if offset else 'xb') as output:
                        while chunk := source.read(8 * 1024 * 1024):
                            output.write(chunk)
                            received += len(chunk)
                            if time.monotonic() - last > 5:
                                print(f'{folder}/{name}: {received // 1024**2}/{entry["size"] // 1024**2} MiB', flush=True)
                                last = time.monotonic()
                if partial.stat().st_size != entry['size']:
                    raise ValueError(f'Incomplete {target}; partial retained')
                actual = digest_file(partial)
                if expected and actual != expected:
                    raise ValueError(f'Checkpoint SHA256 mismatch: {target}; partial retained')
                partial.rename(target)
            actual = digest_file(target)
            if target.stat().st_size != entry['size'] or expected and actual != expected:
                raise ValueError(f'Existing artifact differs: {target}; preserved for inspection')
            record = {'repo': repo, 'revision': revision, 'file': str(target.relative_to(root)),
                      'bytes': entry['size'], 'sha256': actual, 'publisher_sha256': expected}
            receipts['files'] = [item for item in receipts['files'] if item['file'] != record['file']] + [record]
            temporary = receipt_path.with_suffix('.json.tmp')
            temporary.write_text(json.dumps(receipts, indent=2))
            temporary.replace(receipt_path)
            print(f'Verified {folder}/{name}', flush=True)
    print(('MoGe-2 camera weights verified; inference/mesh alignment remain to qualify.' if args.moge_only else
           'Qwen base weights verified. A working Linux runtime and qualified adapter are still required.'
           if args.qwen_only else 'Completion/VAE weights verified. Qwen base and a qualified Linux runtime are required for full SUPRA-Tex.'), flush=True)


if __name__ == '__main__':
    main()
