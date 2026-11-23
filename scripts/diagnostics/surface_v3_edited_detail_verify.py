"""Frozen bounded native cage edits; no application activation or real approval."""
import argparse
from copy import deepcopy
import os
from pathlib import Path
import shutil
import struct
import sys
import time
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
import trimesh
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from genie3d_api.surfaces import edited_detail_v3 as edit, representation_v3 as base
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.autocorrect import digest
from genie3d_api.surfaces.document import load_mesh
from scripts.diagnostics import surface_v3_detail_atlas_verify as previous, surface_v3_organic_family_verify as family
from scripts.diagnostics.surface_v3_representation_verify import read, write, sha, evaluator_agreement, sampled_error
from scripts.diagnostics.surface_v3_organic_verify import region_error
OLD = ROOT/'output/verification/surface-v3-stage5h-fixture-20261112-b'
PARENT = ROOT/'output/verification/surface-v3-stage5h-final-20261112-b'
PROFILE = ROOT/'docs/agent/SURFACE_V3_STAGE5I_PROFILE.json'
CODE = previous.CODE + ['genie3d_api/surfaces/edited_detail_v3.py', 'scripts/diagnostics/surface_v3_edited_detail_verify.py', 'tests/test_surface_edited_detail.py']


def source_operations(folder, old_folder, source, graph, binding, ann, pp, profile):
    """Pick a handle using only source basis influence and source permissions."""
    rest = read(folder/'rest.json'); patch = next(p for p in rest['patches'] if p['id'] == 'chart-1-1')
    layout, _ = base._permissions(source, graph, binding, ann, pp, lambda: None)
    basis_path = old_folder.parent/('source-plan-'+old_folder.name)/(patch['id']+'-original')/'native/basis.bin'
    with basis_path.open('rb') as stream:
        if stream.read(8) != b'GNSUBD2\0': raise ValueError('Source influence native header')
        nv, ns, nnz, level = struct.unpack('<4I', stream.read(16))
        offsets = np.fromfile(stream, '<u4', ns+1); indices = np.fromfile(stream, '<u4', nnz); weights = np.fromfile(stream, '<f8', nnz)
    members = np.asarray(patch['mapping']['vertex_ids'], int)
    if nv != len(patch['surface']['points']) or ns != len(members) or level != 4: raise ValueError('Source influence native dimensions')
    importance = np.asarray(patch['weights'])*layout['weights'][members]
    scores = np.bincount(indices, weights=abs(weights)*np.repeat(importance, np.diff(offsets)), minlength=nv)
    cells = int(round(np.sqrt(nv)))-1
    interior = [j*(cells+1)+i for j in range(1, cells) for i in range(1, cells)]
    control = max(interior, key=lambda i: scores[i])
    normal = np.asarray(next(p['frame'] for p in rest['planning'] if p['id'] == patch['id']))[:3, 2]
    extent = max(source.extents); direction = np.array([1., -.5, .25]); direction /= np.linalg.norm(direction)
    axis = np.array([1., 2., -1]); axis /= np.linalg.norm(axis)
    operations = [dict(kind='identity'), dict(kind='translate', vector=(direction*extent*profile['registered_translation_extent_fraction']).tolist()),
                  dict(kind='rotate', axis=axis.tolist(), angle=profile['registered_rotation_radians'], pivot=source.centroid.tolist()),
                  dict(kind='handle', chart_id=patch['id'], control_index=control, vector=(normal*extent*profile['registered_handle_extent_fraction']).tolist())]
    receipt = dict(source_only=True, native_basis_sha256=sha(basis_path), source_sha256=binding['geometry_sha256'], graph_sha256=digest(graph.graph),
                   chart_id=patch['id'], control_index=control, influence=float(scores[control]), interior_candidates=len(interior), selection='maximum-absolute-native-influence-times-source-local-global-weights-first-tie',
                   operations_sha256=digest(operations), canonical_affine_max_extent_fraction=1e-12, edited_variants=3, identity_controls=1, fresh_shape_noise=False)
    return operations, receipt


def freeze(output):
    previous_manifest = previous.load_fixture(OLD); profile = read(PROFILE); edit.validate_profile(profile)
    output.mkdir(parents=True, exist_ok=False)
    for name in ('profile.json', 'representation-profile.json', 'projection-profile.json', 'authoring-profile.json', 'detail-profile.json'):
        shutil.copyfile(OLD/name, output/name)
    write(output/'edit-profile.json', profile)
    parent_report = read(PARENT/'report.json')
    for case in previous_manifest['cases']:
        name = case['name']; folder = output/name; shutil.copytree(OLD/name, folder)
        source, binding, graph, ann, pp = previous.frozen_case(folder)
        operations, receipt = source_operations(folder, OLD/name, source, graph, binding, ann, pp, profile)
        write(folder/'operations.json', operations); write(folder/'source-edit-plan.json', receipt)
        # Parent correction is loaded only after source-only operations are fixed.
        for old, new in [('atlas.json', 'parent.json'), ('candidate.npz', 'parent-candidate.npz'), ('candidate.glb', 'parent-candidate.glb')]:
            shutil.copyfile(PARENT/name/old, folder/new)
        write(folder/'parent-report.json', next(c for c in parent_report['cases'] if c['name'] == name))
        print(dict(name=name, source_only_plan=receipt, parent_sha256=digest(read(folder/'parent.json'))), flush=True)
    assets = {str(f.relative_to(output)).replace('\\', '/'): sha(f) for f in output.rglob('*') if f.is_file()}
    write(output/'fixture.json', dict(schema='genie.bounded-edited-detail-fixture', version=1, parent_fixture_sha256=sha(OLD/'fixture.json'), parent_results_sha256=sha(PARENT/'report.json'),
          cases=previous_manifest['cases'], objects=previous_manifest['objects'], assets_sha256=assets, code_sha256={f: sha(ROOT/f) for f in CODE}, native_sha256=sha(edit.NATIVE),
          host_ram_reserve_bytes=0, scope='Same four sources, twelve bounded edits and four identity controls; no fresh heldouts, unrestricted editing, real quality or product approval'))
    print(dict(fixture_sha256=sha(output/'fixture.json')), flush=True)


def load_fixture(folder):
    value = read(folder/'fixture.json')
    if value['schema'] != 'genie.bounded-edited-detail-fixture' or value['version'] != 1: raise ValueError('Unsupported edited detail fixture')
    for f, h in value['assets_sha256'].items():
        if sha(folder/f) != h: raise ValueError('Frozen edit asset changed: '+f)
    for f, h in value['code_sha256'].items():
        if sha(ROOT/f) != h: raise ValueError('Frozen edit code changed: '+f)
    if sha(edit.NATIVE) != value['native_sha256']: raise ValueError('Frozen native evaluator changed')
    return value


def oracle(source, mesh, parent, session_root, edit_root, operation, global_weights):
    """Independent transport reconstruction from C++ output, no edit helpers."""
    total = np.zeros_like(source.vertices); mass = np.zeros(len(source.vertices))
    for patch in sorted(parent['rest']['patches'], key=lambda p: p['id']):
        name = patch['id']; members = np.asarray(patch['mapping']['vertex_ids'], int); count = len(members)
        def read_native(path):
            with Path(path).open('rb') as stream:
                if stream.read(8) != b'GNSUBD2\0': raise ValueError('Oracle native header')
                nv, ns, nnz, level = struct.unpack('<4I', stream.read(16))
                if ns != count or nv != len(patch['surface']['points']) or level != 4: raise ValueError('Oracle native dimensions')
                stream.seek((ns+1)*4+nnz*(4+24), 1)
                return [np.fromfile(stream, '<f8', ns*3).reshape(ns, 3) for _ in range(3)]
        n0, u0, v0 = read_native(session_root/'parent-replay/rest'/name/'native/basis.bin')
        n1, u1, v1 = read_native(edit_root/'charts'/name/'basis.bin')
        def frame(u, v):
            x = u/np.sqrt(np.sum(u*u, axis=1))[:, None]
            z = np.cross(u, v); z /= np.sqrt(np.sum(z*z, axis=1))[:, None]
            return np.stack([x, np.cross(z, x), z], axis=2)
        if operation['kind'] == 'identity' or (operation['kind'] == 'handle' and operation['chart_id'] != name):
            delta = np.zeros((count, 3))
        else:
            a, b = frame(u0, v0), frame(u1, v1); t = np.einsum('nik,njk->nij', b, a)
            source_delta = n1-n0+np.einsum('nij,nj->ni', t-np.eye(3), source.vertices[members]-n0)
            extra = np.einsum('nij,nj->ni', t-np.eye(3), mesh.vertices[members]-source.vertices[members])
            delta = global_weights[members, None]*source_delta+extra
        w = np.asarray(patch['weights']); total[members] += w[:, None]*delta; mass[members] += w
    active = (mass > 0) & (global_weights > 0); points = mesh.vertices.copy(); points[active] += total[active]/mass[active, None]
    return trimesh.Trimesh(points, source.faces.copy(), process=False), active


def affine_oracle(source, parent_mesh, operation, global_weights, active):
    points = parent_mesh.vertices.copy(); s = source.vertices[active]; p = points[active].copy(); g = global_weights[active, None]
    if operation['kind'] == 'translate': points[active] += g*np.array(operation['vector'])
    elif operation['kind'] == 'rotate':
        axis = np.array(operation['axis']); x, y, z = axis; angle = operation['angle']; pivot = np.array(operation['pivot'])
        skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
        r = np.cos(angle)*np.eye(3)+(1-np.cos(angle))*np.outer(axis, axis)+np.sin(angle)*skew
        points[active] += g*((s-pivot)@r.T+pivot-s)+(p-s)@(r-np.eye(3)).T
    return points


def negative_controls(session, identity, folder, root):
    rows = []; original = folder/('source.glb' if (folder/'source.glb').exists() else 'input.glb')
    names = ['parent-token', 'revision-token', 'parent-rehash', 'revision', 'cage', 'transport', 'result', 'profile', 'unknown-handle', 'oversized', 'angle']
    for name in names:
        value = deepcopy(identity); tokens = dict(expected_parent_sha256=session.parent_sha256, expected_revision=0)
        expected = ''
        if name == 'parent-token': tokens['expected_parent_sha256'] = '0'*64; expected = 'parent/revision token'
        elif name == 'revision-token': tokens['expected_revision'] = 1; expected = 'parent/revision token'
        elif name == 'parent-rehash':
            value['parent']['detail_receipt']['candidate_sha256'] = '0'*64; value['parent_sha256'] = digest(value['parent']); expected = 'stale bounded edit parent'
        elif name == 'revision': value['revision'] = 2; expected = 'stale bounded edit revision'
        elif name == 'cage': value['charts'][0]['surface']['points'][0][0] += .000001; expected = 'cage/transport replay mismatch'
        elif name == 'transport': value['charts'][0]['receipt']['transport_sha256'] = '0'*64; expected = 'cage/transport replay mismatch'
        elif name == 'result': value['result_sha256'] = '0'*64; expected = 'result hash mismatch'
        elif name == 'profile': value['profile']['maximum_frame_rotation_radians'] *= 2; expected = 'profile/evaluator'
        elif name == 'unknown-handle': value['operation'] = dict(kind='handle', chart_id='unknown', control_index=0, vector=[0,0,0]); expected = 'unknown handle'
        elif name == 'oversized': value['operation'] = dict(kind='translate', vector=[float(max(session._source.extents))*.001,0,0]); expected = 'control displacement'
        else: value['operation'] = dict(kind='rotate', axis=[0,0,1], angle=.001, pivot=[0,0,0]); expected = 'invalid finite number'
        child = root/name; child.mkdir(parents=True, exist_ok=False); reason = None
        try: session.restore(value, child/'replay', **tokens)
        except ValueError as error: reason = str(error)
        shutil.copyfile(original, child/'delivered.glb')
        row = dict(name=name, passed=bool(reason and expected in reason), expected_reason=expected, actual_reason=reason, source_delivered_exact=sha(original)==sha(child/'delivered.glb'))
        write(child/'report.json', row); rows.append(row)
    return rows


def run_case(fixture, output, case):
    name = case['name']; folder = fixture/name; root = output/name; root.mkdir(); print('session '+name, flush=True)
    source, binding, graph, ann, pp = previous.frozen_case(folder); parent = read(folder/'parent.json'); profile = read(fixture/'edit-profile.json')
    layout, _ = base._permissions(source, graph, binding, ann, pp, lambda: None); g = layout['weights']
    parent_mesh = family.load_npz(folder/'parent-candidate.npz'); source32 = load_mesh((folder/'input.glb').read_bytes())
    original = folder/'source.glb' if case['kind'] == 'real' else folder/'input.glb'
    record = dict(name=name, kind=case['kind'], edits=[], negatives=[], real_quality_approved=False, product_approved=False)
    with edit.Session(parent, source, graph, binding, profile, root/'session') as session:
        np.testing.assert_array_equal(session.base_mesh.vertices, parent_mesh.vertices)
        tokens = dict(expected_parent_sha256=session.parent_sha256, expected_revision=0); identity = None
        for operation in read(folder/'operations.json'):
            kind = operation['kind']; child = root/kind; child.mkdir(); start = time.monotonic()
            row = dict(kind=kind, structurally_qualified=False, qualified=False, choice='preserve-source', stage='author')
            print(name+' '+kind, flush=True)
            try:
                value, candidate, report = session.author(operation, child/'author', **tokens)
                row['fit'] = report; row['candidate_sha256'] = value['result_sha256']
                session.save(child/'edit.json', value, **tokens); loaded = session.load(child/'edit.json', **tokens)
                np.savez(child/'candidate.npz', vertices=candidate.vertices, faces=candidate.faces); candidate.export(child/'candidate.glb')
                exported = load_mesh((child/'candidate.glb').read_bytes())
                expected, active = oracle(source, parent_mesh, parent, session.root, child/'author', operation, g)
                canonical_max = float(np.linalg.norm(candidate.vertices-expected.vertices, axis=1).max())
                affine_max = None
                if kind in ('identity', 'translate', 'rotate'):
                    affine_max = float(np.linalg.norm(candidate.vertices-affine_oracle(source, parent_mesh, operation, g, active), axis=1).max())
                exact = bool(np.array_equal(candidate.vertices[g == 0], source.vertices[g == 0]) and np.array_equal(exported.vertices[g == 0], source32.vertices[g == 0]) and np.array_equal(exported.faces, source.faces))
                export_exact = bool(np.array_equal(exported.vertices, candidate.vertices.astype(np.float32).astype(float)))
                row['oracle'] = dict(canonical_maximum=canonical_max, affine_maximum=affine_max, passed=bool(canonical_max <= max(source.extents)*1e-12 and (affine_max is None or affine_max <= max(source.extents)*1e-12)), exported_float32_exact=export_exact)
                row['exact_locks_export_faces'] = exact
                if kind == 'identity':
                    replay, _ = session.restore(loaded, child/'replay', **tokens)
                    identity = value
                    row.update(identity_exact=bool(np.array_equal(replay.vertices, parent_mesh.vertices) and value['result_sha256'] == parent['result_sha256']), stage='complete')
                    row['structurally_qualified'] = bool(row['identity_exact'] and row['oracle']['passed'] and exact and export_exact)
                else:
                    row['stage'] = 'native-qualification'
                    row['validation'] = edit.qualify(session, loaded, candidate, child/'validation', **tokens)
                    evidence, _, _, _ = previous.protection(case, folder, source, exported, layout); row['protection'] = evidence
                    selected = []
                    if kind == 'rotate': selected = [value['charts'][0], value['charts'][-1]]
                    elif kind == 'handle': selected = [next(p for p in value['charts'] if p['id'] == operation['chart_id'])]
                    row['evaluator'] = {}
                    for patch in selected:
                        destination = child/('evaluator-'+patch['id']); destination.mkdir()
                        row['evaluator'][patch['id']] = evaluator_agreement(patch['surface'], destination)
                    numeric = all(e['passed'] for p in row['evaluator'].values() for e in p.values())
                    row['structurally_qualified'] = bool(row['validation']['structurally_qualified'] and exact and export_exact and evidence['passed'] and row['oracle']['passed'] and numeric)
                    if case['kind'] == 'regression':
                        truth = family.load_npz(folder/'truth.npz')
                        deformed_truth, _ = oracle(source, truth, parent, session.root, child/'author', operation, g)
                        deformed_source, _ = oracle(source, source, parent, session.root, child/'author', operation, g)
                        np.savez(child/'deformed-truth.npz', vertices=deformed_truth.vertices, faces=deformed_truth.faces)
                        np.savez(child/'deformed-source.npz', vertices=deformed_source.vertices, faces=deformed_source.faces)
                        scores = {}
                        with np.load(folder/'cohorts.npz', allow_pickle=False) as cohorts:
                            for label in ('core', 'collar'):
                                before, after = region_error(deformed_source, deformed_truth, cohorts[label]), region_error(exported, deformed_truth, cohorts[label])
                                scores[label] = dict(before=before, after=after, reduction=1-after['rms']/before['rms'], cohort_size=len(cohorts[label]))
                        rp = read(folder/'representation-profile.json'); samples = sampled_error(deformed_source, exported, deformed_truth, expected, rp)
                        floor = float(np.linalg.norm(source.vertices-source32.vertices, axis=1).max())
                        quality = bool(scores['core']['reduction'] >= rp['minimum_core_truth_reduction'] and scores['collar']['after']['rms'] <= scores['collar']['before']['rms']+floor and all(s['candidate_truth']['rms'] <= s['source_truth']['rms']+floor and s['candidate_target']['rms'] <= max(source.extents)*rp['maximum_target_rms_extent_fraction'] for s in samples.values()))
                        row.update(scores=scores, samples=samples, quality=quality, qualified=bool(row['structurally_qualified'] and quality))
                        row['choice'] = 'review-controlled-edited-detail' if row['qualified'] else 'preserve-source'
                    else: row['choice'] = 'review-quality-unapproved' if row['structurally_qualified'] else 'preserve-source'
                    row['stage'] = 'complete'
            except ValueError as error:
                row['failure'] = str(error)
            shutil.copyfile(child/'candidate.glb' if row['qualified'] else original, child/'delivered.glb')
            row['delivered_original_bytes_exact'] = sha(child/'delivered.glb') == sha(original)
            row['seconds'] = time.monotonic()-start; write(child/'report.json', row); record['edits'].append(row)
            print({k: row.get(k) for k in ('kind','stage','structurally_qualified','qualified','failure')}, flush=True)
        if name == 'panda-body' and identity is not None:
            record['negatives'] = negative_controls(session, identity, folder, root/'negatives')
    record['session_closed'] = bool(session.closed and not session._charts and session._base_mesh is None)
    # Persisted handle proposal is replayed in an independently constructed Session.
    if (root/'handle/edit.json').exists():
        with edit.Session(parent, source, graph, binding, profile, root/'fresh-session') as fresh:
            tokens = dict(expected_parent_sha256=fresh.parent_sha256, expected_revision=0)
            value = fresh.load(root/'handle/edit.json', **tokens); result, _ = fresh.restore(value, root/'fresh-handle-replay', **tokens)
            saved = family.load_npz(root/'handle/candidate.npz')
            record['fresh_session_persistence_exact'] = bool(np.array_equal(result.vertices, saved.vertices))
    record['source_graph_unchanged'] = bool(geometry_hash(source.vertices, source.faces)==binding['geometry_sha256'] and digest(graph.graph)==parent['rest']['graph_sha256'])
    write(root/'report.json', record); return record


def run(fixture, output):
    manifest = load_fixture(fixture); output.mkdir(parents=True, exist_ok=False); start = time.monotonic()
    with family.Resources() as resources:
        cases = [run_case(fixture, output, c) for c in manifest['cases']]
    load_fixture(fixture)
    report = dict(schema='genie.bounded-edited-detail-results', version=1, fixture_sha256=sha(fixture/'fixture.json'), cases=cases, seconds=time.monotonic()-start,
                  resources=resources.data, real_quality_approved=False, product_approved=False, fresh_shape_noise=False)
    write(output/'report.json', report)
    print(dict(seconds=report['seconds'], resources=resources.data, structurally_qualified=sum(e['structurally_qualified'] for c in cases for e in c['edits']), qualified=sum(e['qualified'] for c in cases for e in c['edits'])), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('action', choices=('freeze','run')); parser.add_argument('--fixture', type=Path); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'freeze':
        with family.Resources() as resource: freeze(args.output.resolve())
        write(args.output/'freeze-resources.json', resource.data)
    else:
        if args.fixture is None: parser.error('--fixture required for run')
        run(args.fixture.resolve(), args.output.resolve())
