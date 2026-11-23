"""Provision pinned SuperMat artifacts into app-owned storage (never loads models).

The original application environment and pretrained files are not modified.
Hugging Face downloads are resumable; a receipt is published only after hashing.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
SOURCE_REVISION = '4fe25bc6cb8cb7a3ed81ce74512f760dd33f80f4'
WEIGHTS_REVISION = '91ffb8edaf259a1e5bbcbcd53b702ad44d70b709'
BASE_REVISION = 'bb2154823665391b4fb29b0b9cf82a198964ee05'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(8 * 1024**2), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python', type=Path, help='Owned compatible PyTorch interpreter for estimation/SAM2')
    args = parser.parse_args()
    from huggingface_hub import snapshot_download
    from genie3d_api.runtime_paths import WEIGHTS
    root = WEIGHTS / 'supermat'
    source = root / 'source'
    source.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        f'https://api.github.com/repos/hyj542682306/SuperMat/git/trees/{SOURCE_REVISION}?recursive=1',
        headers={'User-Agent': 'Genie3D'})
    tree = json.load(urllib.request.urlopen(request, timeout=30))['tree']
    for entry in tree:
        relative = entry['path']
        if entry['type'] != 'blob' or not (relative.startswith('src/') or relative in ('LICENSE', 'requirements.txt')):
            continue
        target = source / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = urllib.request.urlopen(
            f'https://raw.githubusercontent.com/hyj542682306/SuperMat/{SOURCE_REVISION}/{relative}', timeout=30).read()
        # Git tree SHA binds every downloaded source byte to the pinned commit.
        actual = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
        if actual != entry['sha']:
            raise ValueError(f'Source integrity mismatch: {relative}')
        target.write_bytes(raw)
    print('Pinned SuperMat source installed.', flush=True)
    snapshot_download('oyiya/SuperMat', revision=WEIGHTS_REVISION,
                      allow_patterns=['supermat.pth'], local_dir=root / 'weights', max_workers=1)
    snapshot_download('sd2-community/stable-diffusion-2-1', revision=BASE_REVISION,
        allow_patterns=['model_index.json', 'scheduler/*', 'tokenizer/*', 'text_encoder/config.json',
                        'text_encoder/model.fp16.safetensors', 'unet/config.json',
                        'unet/diffusion_pytorch_model.fp16.safetensors', 'vae/config.json',
                        'vae/diffusion_pytorch_model.fp16.safetensors', 'feature_extractor/*'],
        local_dir=root / 'base', max_workers=1)
    files = []
    for directory in (source, root / 'weights', root / 'base'):
        for path in sorted(directory.rglob('*')):
            if path.is_file() and '.cache' not in path.parts:
                print(f'Hashing {path.relative_to(root)}', flush=True)
                files.append({'file': path.relative_to(root).as_posix(), 'bytes': path.stat().st_size,
                              'sha256': digest(path)})
    known_runtime = ROOT / 'output/experiments/supratex-frontend-runtime/Scripts/python.exe'
    python = (args.python or (known_runtime if known_runtime.is_file() else Path(sys.executable))).resolve()
    if not python.is_file():
        raise FileNotFoundError('The selected material runtime interpreter does not exist')
    receipt = {'source_revision': SOURCE_REVISION, 'weights_revision': WEIGHTS_REVISION,
               'base_revision': BASE_REVISION,
               'python': str(python.relative_to(ROOT)) if python.is_relative_to(ROOT) else str(python), 'files': files}
    (root / 'artifacts.json.tmp').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    (root / 'artifacts.json.tmp').replace(root / 'artifacts.json')
    print('SuperMat artifacts complete; inference/quality qualification still required.', flush=True)


if __name__ == '__main__':
    main()
