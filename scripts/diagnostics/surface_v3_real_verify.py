"""Frozen original-source chart feasibility; never real-shape/product approval.

Explicit manual boxes, complete ordered component maps and existing GIG locks.
No host-RAM admission. Allocation/native failures propagate; geometric contract
abstentions retain their precise stage/reason and the byte-exact original GLB.
"""
import argparse
import os
from pathlib import Path
import shutil
import sys
import time

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import trimesh

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.surfaces import fidelity_v3, intent, organic_v3, representation_v3 as rep
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.autocorrect import digest
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.materials.observations import MaterialCamera, render_buffers, render_preview, look_at_camera
from scripts.diagnostics import surface_v3_organic_family_verify as family
from scripts.diagnostics.surface_v3_representation_verify import read, write, sha, assembly, evaluator_agreement
from scripts.diagnostics.surface_v3_organic_verify import silhouette
from scripts.diagnostics.surface_v2_relief_verify import depth

PROFILE = ROOT/'docs/agent/SURFACE_V3_STAGE5D_PROFILE.json'
CODE = [
    'scripts/diagnostics/surface_v3_real_verify.py', 'tests/test_surface_real_diagnostic.py',
    'scripts/diagnostics/surface_v3_representation_verify.py', 'scripts/diagnostics/surface_v3_organic_family_verify.py',
    'scripts/diagnostics/surface_v3_organic_verify.py', 'scripts/diagnostics/surface_v2_relief_verify.py',
    'genie3d_api/surfaces/organic_v3.py', 'genie3d_api/surfaces/representation_v3.py',
    'genie3d_api/surfaces/fidelity_v3.py', 'genie3d_api/surfaces/intent.py',
    'genie3d_api/surfaces/analysis_v3.py', 'genie3d_api/surfaces/autocorrect.py',
    'genie3d_api/surfaces/subdivision.py', 'genie3d_api/surfaces/validity_v2.py',
    'genie3d_api/surfaces/document.py', 'genie3d_api/materials/observations.py',
    'genie3d-app/src/features/surfaces/subdivision/evaluate.ts',
]


def component_maps(mesh):
    """Identity-coordinate, complete connected-component maps in parent order."""
    points, faces = np.asarray(mesh.vertices), np.asarray(mesh.faces)
    if not np.isfinite(points).all() or not len(faces):
        raise ValueError('Invalid component-map source')
    if not np.array_equal(np.unique(faces), np.arange(len(points))):
        raise ValueError('Component maps require every source vertex incident to a face')
    edges = mesh.edges_unique
    graph = coo_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])), shape=(len(points),)*2).tocsr()
    count, labels = connected_components(graph, directed=False)
    result = []
    for label in range(count):
        vertices = np.flatnonzero(labels == label)
        face_ids = np.flatnonzero(labels[faces[:, 0]] == label)
        inverse = np.full(len(points), -1); inverse[vertices] = np.arange(len(vertices))
        local_faces = inverse[faces[face_ids]]
        if (local_faces < 0).any():
            raise ValueError('Component map has a cross-component attachment')
        child = trimesh.Trimesh(points[vertices].copy(), local_faces, process=False)
        result.append(dict(vertices=vertices, faces=face_ids, local_faces=local_faces,
                           geometry_sha256=geometry_hash(child.vertices, child.faces),
                           closed_oriented=bool(child.is_volume), euler=int(child.euler_number)))
    return result


def validate_maps(mesh, maps):
    expected = component_maps(mesh)
    if len(maps) != len(expected):
        raise ValueError('Incomplete component inventory')
    for actual, reference in zip(maps, expected):
        if set(actual) != set(reference) or any(not np.array_equal(actual[k], reference[k]) for k in reference):
            raise ValueError('Stale, reordered or incomplete component mapping')
    return True


def annotation_for(mesh, case, permitted=None):
    low, high = np.asarray(case['minimum'], float), np.asarray(case['maximum'], float)
    if low.shape != (3,) or high.shape != (3,) or not np.isfinite([low, high]).all() or not ((0 <= low).all() and (high <= 1).all() and (low < high).all()):
        raise ValueError('Invalid manual source box')
    q = (mesh.vertices-mesh.bounds[0])/mesh.extents
    mask = ((q >= low) & (q <= high)).all(axis=1)
    if permitted is not None:
        existing = np.zeros(len(mask), bool); existing[permitted] = True; mask &= existing
    return organic_v3.annotation(mesh, np.flatnonzero(mask).tolist(), np.flatnonzero(~mask).tolist(),
                                 provenance='Stage5d explicit manual normalized source box; not semantic recognition')


def chart_diagnostics(source, ids, frame):
    """Source-only explanation of a height chart; not an acceptance replacement."""
    local = np.column_stack([source.vertices[ids], np.ones(len(ids))])@np.linalg.inv(frame).T
    index = np.full(len(source.vertices), -1); index[ids] = np.arange(len(ids))
    faces = index[source.faces]; faces = faces[(faces >= 0).all(axis=1)]
    if not len(ids):
        return dict(vertices=0, faces=len(faces))
    bounds = np.ptp(local[:, :2], axis=0)
    if (bounds <= 0).any():
        return dict(vertices=len(ids), faces=len(faces), degenerate_bounds=True)
    uv = (local[:, :2]-local[:, :2].min(axis=0))/bounds
    a, b, c = uv[faces[:, 0]], uv[faces[:, 1]], uv[faces[:, 2]]
    area = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0])
    return dict(vertices=len(ids), faces=len(faces), positive=int((area > 1e-14).sum()), negative=int((area < -1e-14).sum()),
                singular=int((np.abs(area) <= 1e-14).sum()), duplicate_uv=len(ids)-len(np.unique(np.round(uv, 12), axis=0)))


def freeze(output):
    p = read(PROFILE)
    if p['schema'] != 'genie.real-chart-experiment' or p['version'] != 1:
        raise ValueError('Unsupported real-source protocol')
    output.mkdir(parents=True, exist_ok=False)
    for label, path in [('engine', p['engine_profile']), ('representation', p['representation_profile']), ('projection', p['projection_profile'])]:
        write(output/f'{label}-profile.json', read(ROOT/path))
    write(output/'profile.json', p)
    rep.validate_profile(read(output/'representation-profile.json'))
    fidelity_v3.validate_profile(read(output/'projection-profile.json'))
    objects = {}
    for name in ('panda', 'car'):
        base = ROOT/p['source_root']/name; folder = output/name; folder.mkdir()
        for target, original in [('source.glb', 'surface/original.glb'), ('reference.png', 'input.png'), ('camera.json', 'camera.json')]:
            shutil.copyfile(base/original, folder/target)
        source = load_mesh((folder/'source.glb').read_bytes())
        binding = intent.source_reference(source, bytes_sha256=sha(folder/'source.glb'))
        graph = intent.load(ROOT/p['graph_root']/name/'intent.json', source, binding)
        intent.save(folder/'graph/intent.json', graph, source, binding)
        maps = component_maps(source); validate_maps(source, maps)
        np.savez(folder/'component-maps.npz', **{f'{key}_{i}': m[key] for i, m in enumerate(maps) for key in ('vertices', 'faces', 'local_faces')})
        inventory = [{k: v for k, v in m.items() if k not in ('vertices', 'faces', 'local_faces')} |
                     dict(vertices=len(m['vertices']), faces=len(m['faces'])) for m in maps]
        write(folder/'inventory.json', dict(source=binding, components=inventory, source_bounds=source.bounds.tolist(), scope='Exact identity-coordinate maps; no welding or semantic labels'))
        if name == 'panda':
            old = ROOT/p['panda_protection_fixture']; manifest = read(old/'fixture.json')
            for file, h in manifest['sha256'].items():
                if sha(old/file) != h:
                    raise ValueError('Existing panda protection fixture changed: '+file)
            if sha(old/'source.glb') != sha(folder/'source.glb'):
                raise ValueError('Panda annotation is bound to another source')
            for file in ('annotation.json', 'protected-depths.npz', 'profile.json'):
                shutil.copyfile(old/file, folder/('prior-'+file))
        audits = family.audit_pair(source, folder/'input-audits')
        write(folder/'input-audits.json', audits)
        camera = MaterialCamera.from_dict(read(folder/'camera.json'))
        buffers = render_buffers(source, camera)
        np.savez(folder/'reference-buffers.npz', depth=buffers[0], faces=buffers[1])
        objects[name] = dict(source=binding, graph_sha256=digest(graph.graph), valid_input=family.input_gate(audits), components=len(maps),
                             vertices=len(source.vertices), faces=len(source.faces))
    assets = {str(f.relative_to(output)).replace('\\', '/'): sha(f) for f in output.rglob('*') if f.is_file()}
    write(output/'fixture.json', dict(schema='genie.real-chart-fixture', version=1, objects=objects, assets_sha256=assets,
                                     code_sha256={f: sha(ROOT/f) for f in CODE}, host_ram_reserve_bytes=0))
    print(dict(fixture_sha256=sha(output/'fixture.json'), objects=objects), flush=True)


def load_fixture(folder):
    manifest = read(folder/'fixture.json')
    if manifest['schema'] != 'genie.real-chart-fixture' or manifest['version'] != 1:
        raise ValueError('Unsupported real-source fixture')
    for f, h in manifest['assets_sha256'].items():
        if sha(folder/f) != h:
            raise ValueError('Frozen real-source asset changed: '+f)
    for f, h in manifest['code_sha256'].items():
        if sha(ROOT/f) != h:
            raise ValueError('Frozen real-source code changed: '+f)
    return manifest


def views(source, candidate, camera, root, ids, *, has_proposal=False):
    """Matched untextured views; explicit changed-region map avoids texture claims."""
    center, extent = source.bounds.mean(axis=0), max(source.extents)
    cameras = {'reference': camera, 'threequarter': look_at_camera(center+extent*np.array([1, .7, 2]), center, 640, 640),
               'top': look_at_camera(center+extent*np.array([.1, 2, .3]), center, 640, 640)}
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(3, 3, figsize=(12, 10))
    permitted = np.zeros(len(source.vertices), bool); permitted[ids] = True
    for row, (name, c) in enumerate(cameras.items()):
        raw = render_preview(source, c); trial = render_preview(candidate, c)
        _, faces, _ = render_buffers(source, c); overlay = raw.copy(); valid = faces >= 0
        patch = np.zeros(faces.shape, bool); patch[valid] = permitted[source.faces[faces[valid]]].all(axis=1)
        overlay[patch, :3] = [45, 165, 125]
        for col, im in enumerate((raw, trial, overlay)):
            axes[row, col].imshow(im); axes[row, col].axis('off')
            axes[row, col].set_title(f'{name}: '+('original', 'proposal (unapproved)' if has_proposal else 'original retained', 'permitted chart')[col])
    fig.tight_layout(); fig.savefig(root/'matched-views.png', dpi=130); plt.close(fig)


def run_case(fixture, root, case, manifest):
    root.mkdir(); folder = fixture/case['object']; source = load_mesh((folder/'source.glb').read_bytes())
    binding = intent.source_reference(source, bytes_sha256=sha(folder/'source.glb'))
    graph = intent.load(folder/'graph/intent.json', source, binding)
    initial = geometry_hash(source.vertices, source.faces); graph_hash = digest(graph.graph)
    ep, rp, pp = [read(fixture/f'{n}-profile.json') for n in ('engine', 'representation', 'projection')]
    permitted = read(folder/'prior-annotation.json')['allowed_vertices'] if case['object'] == 'panda' else None
    ann = annotation_for(source, case, permitted); write(root/'annotation.json', ann)
    record = dict(name=case['name'], object=case['object'], choice='preserve-source', structurally_qualified=False,
                  real_quality_approved=False, product_approved=False, source_sha256=initial, graph_sha256=graph_hash,
                  stage='input', input_valid=manifest['objects'][case['object']]['valid_input'], host_ram_reserve_bytes=0)
    camera = MaterialCamera.from_dict(read(folder/'camera.json'))
    candidate = source; ids = np.array(ann['allowed_vertices'], int)
    try:
        if not manifest['objects'][case['object']]['valid_input']:
            raise ValueError('Whole original source failed canonical/Float32 native input audit')
        record['stage'] = 'permissions'
        layout, ids = rep._permissions(source, graph, binding, ann, ep, lambda: None)
        np.savez(root/'permissions.npz', ids=ids, weights=layout['weights'], core=layout['core'], collar=layout['collar'])
        record['permissions'] = dict(allowed=len(ann['allowed_vertices']), eligible=len(ids), core=len(layout['core']), collar=len(layout['collar']))
        record['stage'] = 'source-chart'
        record['chart'] = chart_diagnostics(source, ids, case['frame'])
        mapping = rep.mapping(source, ids, case['frame'], rp['cells_per_axis']); write(root/'mapping.json', mapping)
        record['stage'] = 'source-only-target'
        target = organic_v3.propose(source, graph, binding, ann, ep)
        write(root/'target-receipt.json', target.receipt)
        np.savez(root/'target.npz', vertices=target.mesh.vertices, faces=target.mesh.faces); target.mesh.export(root/'target.glb')
        record['stage'] = 'representation'
        value, candidate, fit = fidelity_v3.fit(source, graph, binding, ann, ep, target.mesh, case['frame'], rp, pp, root/'fit')
        record['fit'] = fit
        np.savez(root/'candidate.npz', vertices=candidate.vertices, faces=candidate.faces); candidate.export(root/'candidate.glb')
        record['stage'] = 'persistence'
        fidelity_v3.save(root/'representation.json', value, source, graph, binding)
        restored, _ = fidelity_v3.restore(fidelity_v3.load(root/'representation.json', source, graph, binding), source, graph, binding, root/'replay')
        if not np.array_equal(candidate.vertices, restored.vertices) or not np.array_equal(candidate.faces, restored.faces):
            raise ValueError('Native representation persistence differs')
        locked = layout['weights'] == 0; exported = load_mesh((root/'candidate.glb').read_bytes())
        source32 = load_mesh((folder/'source.glb').read_bytes())
        record['exact_locks_export_faces'] = bool(np.array_equal(source.vertices[locked], candidate.vertices[locked]) and
            np.array_equal(source32.vertices[locked], exported.vertices[locked]) and np.array_equal(source.faces, exported.faces))
        record['stage'] = 'aggregate-geometry'
        record['validation'] = assembly(source, candidate, root/'validation')
        record['evaluator'] = evaluator_agreement(value['base']['surface'], root)
        record['stage'] = 'reference-protection'
        target_mask = np.asarray(Image.open(folder/'reference.png').convert('RGBA'))[:, :, 3] > 127
        all_pixels = np.ones(target_mask.shape, bool)
        record['silhouette'] = {label: silhouette(mesh, camera, target_mask, all_pixels)['whole'] for label, mesh in (('source', source32), ('candidate', exported))}
        with np.load(folder/'reference-buffers.npz', allow_pickle=False) as b:
            first_faces, first_depth = b['faces'], b['depth']
        unowned = first_faces >= 0
        unowned[unowned] = locked[source.faces[first_faces[unowned]]].all(axis=1)
        current_depth = render_buffers(exported, camera)[0]
        record['unowned_reference_depths_exact'] = bool(np.array_equal(first_depth[unowned], current_depth[unowned]))
        record['panda_protected_depths_exact'] = None
        if case['object'] == 'panda':
            old = read(folder/'prior-profile.json')
            with np.load(folder/'prior-protected-depths.npz', allow_pickle=False) as d:
                record['panda_protected_depths_exact'] = {name: bool(np.array_equal(d[name], depth(exported, source, roi, size=old['roi_grid_size']))) for name, roi in old['front_depth_rois'].items()}
        preservation = bool(record['exact_locks_export_faces'] and record['unowned_reference_depths_exact'] and
                            (record['panda_protected_depths_exact'] is None or all(record['panda_protected_depths_exact'].values())) and
                            record['silhouette']['candidate']['iou'] >= record['silhouette']['source']['iou'])
        record['structurally_qualified'] = bool(record['validation']['passed'] and preservation and all(x['passed'] for x in record['evaluator'].values()))
        record['choice'] = 'review-unqualified' if record['structurally_qualified'] else 'preserve-source'
        record['candidate_sha256'] = geometry_hash(candidate.vertices, candidate.faces)
        record['maximum_movement'] = float(np.linalg.norm(candidate.vertices-source.vertices, axis=1).max())
        record['stage'] = 'complete'
    except ValueError as error:
        record['abstention'] = str(error)
    # Even a structurally valid real-source proposal remains unapproved. Keep
    # original asset bytes, including metadata/materials, as the delivered model.
    shutil.copyfile(folder/'source.glb', root/'delivered.glb')
    record['delivered_original_bytes_exact'] = sha(root/'delivered.glb') == sha(folder/'source.glb')
    if geometry_hash(source.vertices, source.faces) != initial or digest(graph.graph) != graph_hash:
        raise ValueError('Diagnostic mutated immutable source/graph')
    record['source_and_graph_unchanged'] = True
    views(source, candidate, camera, root, ids, has_proposal=(root/'candidate.glb').exists())
    write(root/'report.json', record); print({k: record.get(k) for k in ('name', 'stage', 'choice', 'abstention')}, flush=True)
    return record


def run(fixture, output):
    manifest = load_fixture(fixture); output.mkdir(parents=True, exist_ok=False)
    p = read(fixture/'profile.json'); start = time.monotonic()
    with family.Resources() as resources:
        cases = [run_case(fixture, output/case['name'], case, manifest) for case in p['cases']]
    load_fixture(fixture)
    report = dict(schema='genie.real-chart-report', version=1, fixture_sha256=sha(fixture/'fixture.json'), cases=cases,
                  seconds=time.monotonic()-start, resources=resources.data, real_quality_approved=False, product_approved=False,
                  scope='Original-source chart/representation feasibility only; silhouette/preservation/fit residuals are not independent 3D accuracy')
    write(output/'report.json', report)
    print(dict(cases=len(cases), structurally_qualified=sum(c['structurally_qualified'] for c in cases), seconds=report['seconds'], resources=resources.data), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('action', choices=['freeze', 'run'])
    parser.add_argument('--fixture', type=Path); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'freeze':
        with family.Resources() as resource:
            freeze(args.output.resolve())
        write(args.output/'freeze-resources.json', resource.data)
    else:
        if args.fixture is None:
            parser.error('--fixture is required for run')
        run(args.fixture.resolve(), args.output.resolve())
