"""Graph-only persistence on Stage1 original-mesh artifacts. No app or inference."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import threading
import time
import zipfile

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
import psutil
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces import intent
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.document import load_mesh


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024**2), b''): digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', required=True, help='Completed Stage1 artifact directory')
    parser.add_argument('--source-glb', action='append', default=[], help='case=original.glb, required for a real-byte-bound case')
    parser.add_argument('--output', required=True, help='Fresh output directory')
    args = parser.parse_args()
    inputs = {}
    for item in args.source_glb:
        label, separator, value = item.partition('=')
        if not separator or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', label) or label in inputs:
            parser.error('Each source must have a unique safe case=path label')
        inputs[label] = Path(value).resolve()
    analysis_root = Path(args.analysis).resolve()
    cases = json.loads(intent._read(analysis_root / 'report.json', intent.MAX_GRAPH_BYTES))['cases']
    if not isinstance(cases, list) or not 1 <= len(cases) <= 16:
        parser.error('Expected 1..16 Stage1 cases')
    names = [c['name'] for c in cases]
    if len(set(names)) != len(names) or any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', name) for name in names):
        parser.error('Unsafe/duplicate Stage1 case label')
    if set(inputs) - set(names): parser.error('Source supplied for an unknown case')
    root = Path(args.output).resolve(); root.mkdir(parents=True, exist_ok=False)
    started = time.monotonic(); stop = threading.Event(); process = psutil.Process()
    resources = dict(peak_sampled_rss_bytes=0, minimum_available_ram_bytes=psutil.virtual_memory().available,
                     available_ram_reserve_bytes=0, scope='Owned graph diagnostic, including source validation and serialization; no inference or app')
    report = dict(status='running', stage='graph-only', cases=[], resources=resources)
    def sample():
        while not stop.is_set():
            resources['peak_sampled_rss_bytes'] = max(resources['peak_sampled_rss_bytes'], process.memory_info().rss)
            resources['minimum_available_ram_bytes'] = min(resources['minimum_available_ram_bytes'], psutil.virtual_memory().available)
            stop.wait(.1)
    sampler = threading.Thread(target=sample, daemon=True); sampler.start()
    try:
        for name in names:
            folder = analysis_root / name
            analysis_path, source_path = folder / 'analysis.json', folder / 'source.npz'
            hashes = {p.name: sha(p) for p in (analysis_path, source_path)}
            analysis = json.loads(intent._read(analysis_path, intent.MAX_ARTIFACT_BYTES))
            # NPZ header/payload bounds are input-format limits, never RAM readings.
            with zipfile.ZipFile(source_path) as archive:
                info = archive.infolist()
                if (len(info) != 2 or {i.filename for i in info} != {'vertices.npy', 'faces.npy'}
                        or sum(i.file_size for i in info) > 24 * 1024**2):
                    raise ValueError('Source NPZ exceeds ordered-source format')
            with np.load(source_path, allow_pickle=False) as arrays:
                mesh = trimesh.Trimesh(arrays['vertices'], arrays['faces'], process=False)
            identity = geometry_hash(mesh.vertices, mesh.faces)
            byte_hash = None
            if analysis['source']['bytes_sha256'] is not None:
                if name not in inputs: raise ValueError(f'Original GLB required for {name}')
                original = inputs[name]
                if original.stat().st_size > 256 * 1024**2: raise ValueError('Source GLB input byte limit')
                byte_hash = sha(original)
                if byte_hash != analysis['source']['bytes_sha256']: raise ValueError('Original GLB identity mismatch')
                loaded = load_mesh(original.read_bytes())
                if geometry_hash(loaded.vertices, loaded.faces) != identity: raise ValueError('Original GLB ordered geometry mismatch')
                del loaded
            binding = intent.source_reference(mesh, bytes_sha256=byte_hash)
            bundle = intent.from_analysis(analysis, mesh, binding)
            target = root / name / 'intent.json'; intent.save(target, bundle, mesh, binding)
            reopened = intent.load(target, mesh, binding)
            if reopened != bundle: raise RuntimeError('Graph-only roundtrip changed evidence/references')
            stale = dict(binding, geometry_sha256='0' * 64)
            try: intent.load(target, mesh, stale)
            except ValueError: stale_rejected = True
            else: raise RuntimeError('Stale source was accepted')
            future = copy.deepcopy(bundle); future.graph['version'] = 2
            try: intent.validate(future, mesh, binding)
            except ValueError: version_rejected = True
            else: raise RuntimeError('Unsupported version accepted')
            source_unchanged = geometry_hash(mesh.vertices, mesh.faces) == identity and all(sha(folder / p) == value for p, value in hashes.items())
            if byte_hash is not None: source_unchanged &= sha(inputs[name]) == byte_hash
            if not source_unchanged: raise RuntimeError('Source changed')
            report['cases'].append(dict(name=name, graph_id=bundle.graph['id'], revision=1, source_sha256=identity,
                source_unchanged=True, roundtrip_exact=True, stale_source_rejected=stale_rejected, unsupported_version_rejected=version_rejected,
                regions=len(bundle.graph['regions']), features=len(bundle.graph['features']), relationships=len(bundle.graph['relationships']),
                constraints=len(bundle.graph['constraints']), graph_bytes=target.stat().st_size,
                artifact_bytes=sum(len(data) for data in bundle.artifacts.values()), intent_sha256=sha(target), correction_authorized=False))
            del bundle, reopened, future, analysis, mesh
        report['status'] = 'completed-graph-roundtrip'
        report['code_sha256'] = {name: sha(Path(name)) for name in ('genie3d_api/surfaces/intent.py', 'scripts/diagnostics/surface_v3_intent_verify.py')}
    except BaseException as error:
        report.update(status='failed', error=f'{type(error).__name__}: {error}')
        raise
    finally:
        stop.set(); sampler.join(2); resources['elapsed_seconds'] = time.monotonic() - started
        (root / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report))


if __name__ == '__main__': main()
