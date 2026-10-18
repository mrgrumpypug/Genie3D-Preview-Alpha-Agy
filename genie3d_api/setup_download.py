"""Resumable verified downloads. Only promote a complete, hashed file."""
import hashlib
import os
import time
import urllib.request
from pathlib import Path


def verified(path, specification):
    path = Path(path)
    if not path.is_file() or path.stat().st_size != specification['size']:
        return False
    algorithm = 'sha256' if specification.get('sha256') else 'sha1'
    digest = hashlib.new(algorithm)
    if algorithm == 'sha1':
        digest.update(f"blob {specification['size']}\0".encode())
    with path.open('rb') as reader:
        while block := reader.read(4 * 1024 * 1024):
            digest.update(block)
    return digest.hexdigest() == (specification.get('sha256') or specification['git_blob'])


def download(urls, destination, specification, progress=lambda *_: None):
    destination = Path(destination)
    if verified(destination, specification):
        progress(specification['size'], specification['size'])
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + '.partial')
    failure = None
    for attempt in range(3):
        for url in urls:
            try:
                offset = partial.stat().st_size if partial.exists() else 0
                if offset > specification['size']:
                    raise ValueError('Partial file is larger than the pinned payload; choose a fresh download folder.')
                if offset == specification['size']:
                    if verified(partial, specification):
                        os.replace(partial, destination)
                        return destination
                    # Retain rejected bytes as evidence; retry from zero.
                    partial.rename(partial.with_name(partial.name + f'.rejected-{time.time_ns()}'))
                    offset = 0
                request = urllib.request.Request(url, headers={'User-Agent': 'Genie3D-Setup/0.1',
                    **({'Range': f'bytes={offset}-'} if offset else {})})
                with urllib.request.urlopen(request, timeout=60) as response:
                    if offset and response.status == 206:
                        if not response.headers.get('Content-Range', '').startswith(f'bytes {offset}-'):
                            raise ValueError('Server returned the wrong resume range')
                    elif response.status == 200:
                        offset = 0  # Server ignored Range; restart this partial safely.
                    else:
                        raise ValueError(f'Unexpected download status {response.status}')
                    with partial.open('ab' if offset else 'wb') as writer:
                        while block := response.read(1024 * 1024):
                            offset += len(block)
                            if offset > specification['size']:
                                raise ValueError('Server sent more bytes than the pinned payload')
                            writer.write(block)
                            progress(offset, specification['size'])
                if not verified(partial, specification):
                    if partial.stat().st_size == specification['size']:
                        partial.rename(partial.with_name(partial.name + f'.rejected-{time.time_ns()}'))
                    raise ValueError('Downloaded file is incomplete or its checksum differs; retry is safe.')
                os.replace(partial, destination)
                return destination
            except Exception as error:
                failure = error
        if attempt < 2:
            time.sleep(attempt + 1)
    raise RuntimeError(f'Download failed after retries: {failure}') from failure
