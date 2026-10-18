"""CPU-only immutable Fusion 2.5 replay from saved registered hypotheses."""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '2'
os.environ['OMP_NUM_THREADS'] = '2'
from pathlib import Path
import argparse
import json
import sys
import time
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.fusion_buffers import DiskMeshes, save_geometry
from genie3d_api.fusion_evidence import EvidenceBundle, compute_support
from genie3d_api.fusion_geometry import upright_transform
from genie3d_api.fusion_25 import blend_candidates, artifact_hash, geometry_hash
from genie3d_api.fusion_resources import ResourceMonitor


def run(source, output, candidates=None):
    source, output = Path(source), Path(output)
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    generation_settings = None
    entries, paths, indices = [], [], []
    if (source/'automatic-spec.json').is_file():
        spec = json.loads((source/'automatic-spec.json').read_text())
        evidence = EvidenceBundle.load(source/spec['evidence'])
        order = candidates or list(range(len(spec['surfaces'])))
        for i in order:
            path = source/spec['surfaces'][i]
            paths.append(path)
            indices.append(spec['source_indices'][i])
            entries.append(dict(candidate=len(paths)-1, original_candidate=i, path=str(path.resolve()),
                sha256=artifact_hash(path), generator=None, generator_evidence='Original generator not recorded in NPZ input manifest; producer script consumes registered Hunyuan priors',
                source_index=indices[-1]))
    else:
        state = json.loads((source/'state.json').read_text(encoding='utf-8'))
        generation_settings = {key: state['settings'].get(key) for key in ('steps', 'guidance', 'octree_res', 'seed')}
        evidence = EvidenceBundle.load(source/'evidence.npz')
        priors = [p for p in state['priors'] if p.get('transform') is not None]
        for i in candidates or list(range(len(priors))):
            p = priors[i]
            original = source/p['path']
            mesh = trimesh.load(original, force='mesh', process=False)
            mesh.apply_transform(np.asarray(p['transform']))
            paths.append(save_geometry(output/f'input-{len(paths)}.npz', mesh))
            indices.append(evidence.source_ids.index(p['source_id']))
            entries.append(dict(candidate=len(paths)-1, original_candidate=i, path=str(original.resolve()),
                sha256=artifact_hash(original), generator='Hunyuan3D-2.1', source_index=indices[-1], seed=p['seed'],
                registration_transform=p['transform']))
    if evidence.support is None or evidence.conflict is None:
        evidence = compute_support(evidence)
    meshes = DiskMeshes(paths)
    monitor = ResourceMonitor().start()
    try:
        result, report = blend_candidates(meshes, indices, evidence, output, log=lambda m: print(m, flush=True))
        report['candidates'] = entries
        report['candidate_generation_settings'] = generation_settings
        report['standalone_baseline'] = dict(available=False, reason='No independently identified ordinary single-image comparison supplied; candidates themselves are independent single-image Hunyuan hypotheses.')
        report['cached_only'] = True
        transform = upright_transform(evidence, result)
        report['canonical_transform'] = transform.tolist()
        # Shared transform permits direct before/after comparison.
        comparison, labels = [], []
        for i in range(len(meshes)):
            mesh = meshes[i]
            entries[i]['geometry_hash'] = geometry_hash(mesh)
            mesh.apply_transform(transform)
            mesh.export(output/f'candidate-{i}.glb')
            comparison.append(mesh)
            labels.append(f'candidate {i}')
        result.apply_transform(transform)
        report['export_geometry_hash'] = geometry_hash(result)
        result.export(output/'result.glb')
        reopened = trimesh.load(output/'result.glb', force='mesh', process=False)
        report['export_roundtrip'] = dict(faces_identical=bool(np.array_equal(reopened.faces, result.faces)),
            max_vertex_error=float(np.max(np.abs(reopened.vertices-result.vertices))),
            geometry_hash=geometry_hash(reopened))
        report['final_artifact'] = dict(path=str((output/'result.glb').resolve()), sha256=artifact_hash(output/'result.glb'))
        report['cadfit'] = dict(executed=False, reason='Cached geometry prototype; no fitting requested')
        report['seconds'] = round(time.perf_counter()-started, 3)
        report['resources'] = monitor.finish()
        report['source_artifacts_unchanged'] = all(artifact_hash(e['path']) == e['sha256'] for e in entries)
        overlay = trimesh.load(output/'fusion25-contributions.glb', force='mesh', process=False)
        overlay.apply_transform(transform)
        overlay.export(output/'contributions.glb')
        comparison.append(result)
        labels.append('Fusion 2.5' if report['accepted'] else 'NO FUSION')
        from scripts.diagnostics.fusion_reference_recover import render_comparison
        render_comparison(comparison, labels, output/'comparison.png')
        (output/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(json.dumps({k: report[k] for k in ('status', 'modified_vertices', 'maximum_displacement', 'seconds', 'export_roundtrip')}), flush=True)
    except BaseException as error:
        (output/'failure.json').write_text(json.dumps(dict(status='failed', reason=str(error)), indent=2), encoding='utf-8')
        raise
    finally:
        monitor.finish()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--candidates', type=int, nargs='+')
    args = parser.parse_args()
    run(args.source, args.output, args.candidates)
