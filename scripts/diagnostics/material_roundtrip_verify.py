"""Check a real reconstruction and Three.js export against the retained geometry."""
from pathlib import Path
import argparse
import hashlib
import io
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def main():
    import numpy as np
    import trimesh
    from genie3d_api.materials.reconstruction import (load_surface, portable_metadata,
        recover_checkpoint_normals, revise, decode_png, surface_hash)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--original', type=Path, required=True)
    parser.add_argument('--asset', type=Path, required=True)
    parser.add_argument('--three-export', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    report = {'status': 'running', 'checks': {}}
    try:
        original = load_surface(trimesh.load(args.original, process=False))
        hashes = {}
        for name, path in (('reconstructed', args.asset), ('three_export', args.three_export)):
            mesh = load_surface(trimesh.load(path, process=False))
            actual_normals = np.asarray(mesh.vertex_normals).copy()
            assert recover_checkpoint_normals(mesh, args.original), 'Triangle surface differs from retained original'
            normal_error = float(np.max(np.linalg.norm(actual_normals-mesh.vertex_normals, axis=1)))
            assert normal_error < 1e-5, f'Smooth normals differ: {normal_error}'
            assert len(mesh.faces) == len(original.faces)
            metadata = portable_metadata(mesh)
            assert metadata['coverage']['uncovered_fraction'] == 0
            images = metadata['images']
            assert np.shape(mesh.visual.material.baseColorTexture)[:2] == (metadata['atlas_size'],)*2
            assert mesh.visual.material.metallicRoughnessTexture is not None
            # Verify portable property correspondence after an actual renderer export.
            labels = decode_png(images['region_atlas'])
            present = set(np.unique(labels)) - {0}
            # Tiny reference-only regions can be excluded by trusted visibility
            # tests. Verify an actual atlas region, not an arbitrary list entry.
            region = next(region for region in metadata['regions'] if region['id'] in present)
            updated, _ = revise(mesh, [{'id': region['id'], 'overrides': {'roughness': .73}}])
            selected = labels == region['id']
            assert selected.any()
            assert (np.asarray(updated.visual.material.metallicRoughnessTexture)[selected, 1] == round(.73*255)).all()
            reopened = load_surface(trimesh.load(io.BytesIO(updated.export(file_type='glb')), file_type='glb', process=False))
            assert portable_metadata(reopened)['revision'] == metadata['revision']+1
            hashes[name] = surface_hash(mesh)
            report['checks'][name] = {'triangles': len(mesh.faces), 'max_normal_error': normal_error,
                'atlas': metadata['atlas_size'], 'regions': len(metadata['regions']), 'coverage': metadata['coverage'],
                'portable_property_revision': True, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        assert hashes['reconstructed'] == hashes['three_export'], 'Renderer export reordered the portable surface'
        report['status'] = 'passed'
    except Exception as error:
        import traceback
        (args.output/'failure.txt').write_text(traceback.format_exc(), encoding='utf-8')
        report['status'], report['error'] = 'failed', str(error)
    (args.output/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
