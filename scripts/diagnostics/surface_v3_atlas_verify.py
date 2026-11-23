"""Freeze and measure connected source atlases; real quality remains unapproved."""
import argparse
from copy import deepcopy
import os
from pathlib import Path
import shutil
import sys
import time

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
from PIL import Image
import trimesh

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from genie3d_api.surfaces import atlas_v3 as atlas, intent, organic_v3, representation_v3 as base
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.autocorrect import digest
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.materials.observations import MaterialCamera, render_buffers
from scripts.diagnostics import surface_v3_organic_family_verify as family, surface_v3_real_verify as real
from scripts.diagnostics.surface_v3_representation_verify import read, write, sha, evaluator_agreement, sampled_error
from scripts.diagnostics.surface_v3_organic_verify import region_error, silhouette
from scripts.diagnostics.surface_v2_relief_verify import depth

PROFILE = ROOT/'docs/agent/SURFACE_V3_STAGE5E_PROFILE.json'
OLD_REAL = ROOT/'output/verification/surface-v3-stage5d-fixture-20261112-a'
OLD_RUN = ROOT/'output/verification/surface-v3-stage5d-final-20261112-a'
OLD_ORGANIC = ROOT/'output/verification/surface-v3-stage4b-fixture-20261112-a'
FAMILY = ROOT/'output/verification/surface-v3-stage4c-fixture-20261112-a'
TARGETS = ROOT/'output/verification/surface-v3-stage4c-final-20261112-a'
CASES = [dict(name='panda-body', kind='real', object='panda'), dict(name='car-hood', kind='real', object='car'),
         dict(name='a-dev-73129', kind='regression', family='a'), dict(name='b-held-429293', kind='regression', family='b')]
CODE = real.CODE+['genie3d_api/surfaces/atlas_v3.py', 'scripts/diagnostics/surface_v3_atlas_verify.py', 'tests/test_surface_atlas.py']


def frozen_case(folder):
    source = family.load_npz(folder/'input.npz'); binding = read(folder/'binding.json')
    graph = intent.load(folder/'graph/intent.json', source, binding)
    ann, pp = read(folder/'annotation.json'), read(folder/'engine-profile.json')
    return source, binding, graph, ann, pp


def freeze(output):
    real.load_fixture(OLD_REAL); family.load_fixture(FAMILY)
    output.mkdir(parents=True, exist_ok=False)
    for name, file in [('profile', PROFILE), ('representation-profile', ROOT/'docs/agent/SURFACE_V3_STAGE5_PROFILE.json'), ('projection-profile', ROOT/'docs/agent/SURFACE_V3_STAGE5B_PROFILE.json')]:
        write(output/f'{name}.json', read(file))
    objects = {}
    for case in CASES:
        name = case['name']; folder = output/name; folder.mkdir(); print('freeze '+name, flush=True)
        if case['kind'] == 'real':
            old = OLD_REAL/case['object']
            for file in ('source.glb', 'camera.json', 'reference.png', 'reference-buffers.npz', 'component-maps.npz', 'inventory.json'):
                shutil.copyfile(old/file, folder/file)
            source = load_mesh((folder/'source.glb').read_bytes()); source.export(folder/'input.glb')
            np.savez(folder/'input.npz', vertices=source.vertices, faces=source.faces)
            binding = intent.source_reference(source, bytes_sha256=sha(folder/'source.glb'))
            graph = intent.load(old/'graph/intent.json', source, binding)
            pp = read(OLD_REAL/'engine-profile.json')
            if case['object'] == 'panda':
                ann = read(OLD_ORGANIC/'annotation.json'); frame = np.eye(4).tolist()
                for file in ('protected-depths.npz', 'profile.json'):
                    shutil.copyfile(OLD_ORGANIC/file, folder/('prior-'+file))
                shutil.copyfile(OLD_ORGANIC/'cohorts.npz', folder/'cohorts.npz')
            else:
                ann = read(OLD_RUN/name/'annotation.json'); frame = next(c['frame'] for c in read(OLD_REAL/'profile.json')['cases'] if c['name'] == name)
        else:
            old = FAMILY/name
            for file in ('input.npz', 'input.glb', 'truth.npz', 'truth.glb', 'camera.json', 'detail-depths.npz', 'body-mask.npy', 'truth-mask.npy', 'fixture-case.json'):
                shutil.copyfile(old/file, folder/file)
            source = family.load_npz(folder/'input.npz'); binding = intent.source_reference(source)
            graph = intent.load(old/'graph/intent.json', source, binding)
            ann, frame = read(old/'annotation.json'), read(old/'frame.json'); pp = read(FAMILY/'engine-profile.json')
            shutil.copyfile(FAMILY/('family-'+case['family'])/'cohorts.npz', folder/'cohorts.npz')
            shutil.copyfile(FAMILY/('family-'+case['family'])/'truth-local.npz', folder/'truth-local.npz')
            write(folder/'family-profile.json', read(FAMILY/'profile.json'))
        intent.save(folder/'graph/intent.json', graph, source, binding)
        write(folder/'binding.json', binding); write(folder/'annotation.json', ann); write(folder/'engine-profile.json', pp); write(folder/'frame.json', frame)
        # Source-only support/frame selection precedes any new target generation.
        planning = atlas.grid_plan(source, graph, binding, ann, pp, frame); write(folder/'planning.json', planning)
        if case['kind'] == 'regression':
            previous = read(TARGETS/name/'report.json')
            if not previous['qualified']: raise ValueError('Prior controlled target was not qualified')
            shutil.copyfile(TARGETS/name/'candidate.npz', folder/'target.npz')
            shutil.copyfile(TARGETS/name/'candidate-receipt.json', folder/'target-receipt.json')
        elif case['object'] == 'car':
            shutil.copyfile(OLD_RUN/name/'target.npz', folder/'target.npz')
            shutil.copyfile(OLD_RUN/name/'target-receipt.json', folder/'target-receipt.json')
        else:
            target = organic_v3.propose(source.copy(), graph, binding, ann, pp)
            np.savez(folder/'target.npz', vertices=target.mesh.vertices, faces=target.mesh.faces); write(folder/'target-receipt.json', target.receipt)
            previous = read(ROOT/'output/verification/surface-v3-stage4b-final-20261112-a/original/candidate-receipt.json')
            if target.receipt['candidate_sha256'] != previous['candidate_sha256']:
                raise ValueError('Original panda unchanged-kernel target did not reproduce')
        target = family.load_npz(folder/'target.npz'); receipt = read(folder/'target-receipt.json')
        if geometry_hash(target.vertices, target.faces) != receipt['candidate_sha256']:
            raise ValueError('Frozen target receipt mismatch')
        audits = family.audit_pair(source, folder/'input-audits'); write(folder/'input-audits.json', audits)
        layout, ids = base._permissions(source, graph, binding, ann, pp, lambda: None)
        if case['kind'] == 'real' and case['object'] == 'panda':
            with np.load(OLD_RUN/name/'permissions.npz', allow_pickle=False) as d:
                if not np.array_equal(d['weights'], layout['weights']): raise ValueError('Broad panda original cohort changed')
        objects[name] = dict(source_sha256=binding['geometry_sha256'], graph_sha256=digest(graph.graph), target_sha256=receipt['candidate_sha256'],
                             eligible=len(ids), core=len(layout['core']), collar=len(layout['collar']), input_valid=family.input_gate(audits),
                             planned=len(planning), source_plan_abstentions=[p['id'] for p in planning if p['failure'] is not None])
        print(dict(name=name, **objects[name]), flush=True)
    assets = {str(f.relative_to(output)).replace('\\', '/'): sha(f) for f in output.rglob('*') if f.is_file()}
    write(output/'fixture.json', dict(schema='genie.source-atlas-fixture', version=1, cases=CASES, objects=objects, assets_sha256=assets,
                                     code_sha256={f: sha(ROOT/f) for f in CODE}, host_ram_reserve_bytes=0,
                                     scope='Two prior analytic regressions, not fresh heldouts; original panda/car quality unapproved'))
    print(dict(fixture_sha256=sha(output/'fixture.json')), flush=True)


def load_fixture(folder):
    value = read(folder/'fixture.json')
    if value['schema'] != 'genie.source-atlas-fixture' or value['version'] != 1: raise ValueError('Unsupported atlas fixture')
    for f, h in value['assets_sha256'].items():
        if sha(folder/f) != h: raise ValueError('Frozen atlas asset changed: '+f)
    for f, h in value['code_sha256'].items():
        if sha(ROOT/f) != h: raise ValueError('Frozen atlas code changed: '+f)
    return value


def protection(case, folder, source, candidate, layout):
    source32 = load_mesh((folder/'input.glb').read_bytes()); locked = layout['weights'] == 0
    camera = MaterialCamera.from_dict(read(folder/'camera.json')); features = {}
    if case['kind'] == 'real':
        mask = np.asarray(Image.open(folder/'reference.png').convert('RGBA'))[:, :, 3] > 127; body = np.ones(mask.shape, bool)
        outlines = {name: silhouette(m, camera, mask, body) for name, m in [('source', source32), ('candidate', candidate)]}
        with np.load(folder/'reference-buffers.npz', allow_pickle=False) as d:
            face, frozen_depth = d['faces'], d['depth']
        unowned = face >= 0; unowned[unowned] = locked[source.faces[face[unowned]]].all(axis=1)
        features['unowned_reference_depths'] = bool(np.array_equal(frozen_depth[unowned], render_buffers(candidate, camera)[0][unowned]))
        local_source, local_candidate = source32, candidate
        if case['object'] == 'panda':
            prior = read(folder/'prior-profile.json')
            with np.load(folder/'prior-protected-depths.npz', allow_pickle=False) as d:
                for name, roi in prior['front_depth_rois'].items(): features[name] = bool(np.array_equal(d[name], depth(candidate, source, roi, size=prior['roi_grid_size'])))
    else:
        inverse = np.linalg.inv(np.array(read(folder/'frame.json')))
        local_source, local_candidate = family.transform_mesh(source32, inverse), family.transform_mesh(candidate, inverse)
        local_truth = family.load_npz(folder/'truth-local.npz'); prior = read(folder/'family-profile.json')
        with np.load(folder/'detail-depths.npz', allow_pickle=False) as d:
            for name, roi in prior['front_depth_rois'].items(): features[name] = bool(np.array_equal(d[name], depth(local_candidate, local_truth, roi, size=prior['roi_grid_size'])))
        mask, body = np.load(folder/'truth-mask.npy', allow_pickle=False), np.load(folder/'body-mask.npy', allow_pickle=False)
        outlines = {name: silhouette(m, camera, mask, body) for name, m in [('source', local_source), ('candidate', local_candidate)]}
    reference = all(outlines['candidate'][name]['iou'] >= outlines['source'][name]['iou'] for name in ('whole', 'body'))
    return dict(passed=bool(reference and all(features.values())), detail_exact=features, silhouette=outlines), local_source, local_candidate, camera


def run_case(fixture, output, case, manifest):
    name = case['name']; folder = fixture/name; root = output/name; root.mkdir(); print('fit '+name, flush=True)
    source, binding, graph, ann, pp = frozen_case(folder); target = family.load_npz(folder/'target.npz')
    profile, rp, projection = [read(fixture/(n+'.json')) for n in ('profile', 'representation-profile', 'projection-profile')]
    record = dict(name=name, kind=case['kind'], qualified=False, structurally_qualified=False, real_quality_approved=False, product_approved=False,
                  choice='preserve-source', stage='input', source_sha256=binding['geometry_sha256'], graph_sha256=digest(graph.graph))
    start_source, start_graph = record['source_sha256'], record['graph_sha256']
    try:
        if not manifest['objects'][name]['input_valid']: raise ValueError('Original source native audit failed')
        record['stage'] = 'atlas-fit'
        value, candidate, report = atlas.fit(source, graph, binding, ann, pp, target, read(folder/'planning.json'), rp, projection, profile, root/'fit')
        record['fit'] = report; record['patches'] = len(value['patches']); record['abstentions'] = value['abstentions']
        atlas.save(root/'atlas.json', value, source, graph, binding); loaded = atlas.load(root/'atlas.json', source, graph, binding)
        np.savez(root/'candidate.npz', vertices=candidate.vertices, faces=candidate.faces); candidate.export(root/'candidate.glb')
        exported = load_mesh((root/'candidate.glb').read_bytes()); source32 = load_mesh((folder/'input.glb').read_bytes())
        layout, ids = base._permissions(source, graph, binding, ann, pp, lambda: None); locked = layout['weights'] == 0
        exact = bool(np.array_equal(candidate.vertices[locked], source.vertices[locked]) and np.array_equal(exported.vertices[locked], source32.vertices[locked]) and np.array_equal(exported.faces, source.faces))
        record['stage'] = 'aggregate-validation'; record['validation'] = atlas.qualify(loaded, source, graph, binding, candidate, root/'validation')
        record['stage'] = 'protection-quality'; evidence, ls, lc, camera = protection(case, folder, source, exported, layout)
        record['protection'] = evidence; record['exact_locks_export_faces'] = exact
        # Predeclared canonical endpoint cages provide numeric evaluator checks;
        # every local field is separately reconstructed by typed native replay.
        selected = sorted(value['patches'], key=lambda p: p['id']); selected = [selected[0], selected[-1]] if len(selected) > 1 else selected
        record['evaluator'] = {}
        for patch in selected:
            child_root = root/('evaluator-'+patch['id']); child_root.mkdir()
            record['evaluator'][patch['id']] = evaluator_agreement(patch['representation']['base']['surface'], child_root)
        structural = bool(exact and evidence['passed'] and record['validation']['structurally_qualified'] and all(e['passed'] for p in record['evaluator'].values() for e in p.values()))
        record['structurally_qualified'] = structural
        if case['kind'] == 'regression':
            truth = family.load_npz(folder/'truth.npz'); scores = {}
            with np.load(folder/'cohorts.npz', allow_pickle=False) as cohorts:
                for label in ('core', 'collar'):
                    before, after = region_error(source, truth, cohorts[label]), region_error(exported, truth, cohorts[label])
                    scores[label] = dict(before=before, after=after, reduction=1-after['rms']/before['rms'])
            floor = float(np.linalg.norm(source.vertices-source32.vertices, axis=1).max())
            samples = sampled_error(source, exported, truth, target, rp)
            quality = bool(scores['core']['reduction'] >= rp['minimum_core_truth_reduction'] and scores['collar']['after']['rms'] <= scores['collar']['before']['rms']+floor and
                           all(s['candidate_truth']['rms'] <= s['source_truth']['rms']+floor and s['candidate_target']['rms'] <= max(source.extents)*rp['maximum_target_rms_extent_fraction'] for s in samples.values()))
            record.update(scores=scores, samples=samples, quality=quality, qualified=bool(structural and quality))
            record['choice'] = 'review-controlled-atlas' if record['qualified'] else 'preserve-source'
        else:
            record['choice'] = 'review-quality-unapproved' if structural else 'preserve-source'
        record['candidate_sha256'] = value['result_sha256']; record['stage'] = 'complete'
        real.views(ls, lc, camera, root, ids, has_proposal=True)
    except ValueError as error:
        record['failure'] = str(error)
        if (root/'fit/attempt.json').exists():
            attempt = read(root/'fit/attempt.json'); record['fit'] = attempt['report']; record['abstentions'] = attempt['representation']['abstentions']
    # Real objects always retain the original asset metadata as well as geometry.
    original = folder/'source.glb' if case['kind'] == 'real' else folder/'input.glb'
    shutil.copyfile(root/'candidate.glb' if record['qualified'] else original, root/'delivered.glb')
    record['delivered_original_bytes_exact'] = sha(root/'delivered.glb') == sha(original)
    if geometry_hash(source.vertices, source.faces) != start_source or digest(graph.graph) != start_graph: raise ValueError('Source or GIG mutated')
    record['source_graph_unchanged'] = True; write(root/'report.json', record)
    print({k: record.get(k) for k in ('name', 'stage', 'qualified', 'structurally_qualified', 'failure')}, flush=True)
    return record


def negatives(fixture, output):
    folder = fixture/'panda-body'; source, binding, graph, _, _ = frozen_case(folder)
    first = output/'panda-body'; path = first/'atlas.json'
    value = read(path) if path.exists() else read(first/'fit/attempt.json')['representation']
    rows = []
    for name in ('coverage', 'global-permission', 'stale-source'):
        root = output/('negative-'+name); root.mkdir(); changed = deepcopy(value)
        if name == 'coverage':
            changed['patches'] = []; changed['abstentions'] = [dict(id=s['id'], reason='declared missing support') for s in changed['planning']]
            expected = 'coverage/overlap/seam/movement'
        elif name == 'global-permission':
            extra = next(i for i in range(len(source.vertices)) if i not in set(changed['annotation']['allowed_vertices']))
            changed['planning'][0]['allowed_vertices'] = sorted(set(changed['planning'][0]['allowed_vertices']+[extra])); expected = 'global permissions'
        else:
            changed['source']['geometry_sha256'] = '0'*64; expected = 'stale atlas source/graph'
        passed = False; reason = None
        try: atlas.restore(changed, source, graph, binding, root/'replay')
        except ValueError as error:
            reason = str(error); passed = expected in reason
        shutil.copyfile(folder/'source.glb', root/'delivered.glb')
        row = dict(name=name, expected_reason=expected, actual_reason=reason, passed=passed, source_delivered_exact=sha(root/'delivered.glb') == sha(folder/'source.glb'))
        write(root/'report.json', row); rows.append(row)
    return rows


def run(fixture, output):
    manifest = load_fixture(fixture); output.mkdir(parents=True, exist_ok=False); start = time.monotonic()
    with family.Resources() as resources:
        reports = [run_case(fixture, output, c, manifest) for c in manifest['cases']]
        controls = negatives(fixture, output)
    load_fixture(fixture)
    report = dict(schema='genie.source-atlas-results', version=1, fixture_sha256=sha(fixture/'fixture.json'), cases=reports, negatives=controls,
                  seconds=time.monotonic()-start, resources=resources.data, real_quality_approved=False, product_approved=False)
    write(output/'report.json', report); print(dict(seconds=report['seconds'], resources=resources.data, structurally_qualified=sum(c['structurally_qualified'] for c in reports), qualified_regressions=sum(c['qualified'] for c in reports), negatives_pass=sum(c['passed'] for c in controls)), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('action', choices=('freeze', 'run')); p.add_argument('--fixture', type=Path); p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if args.action == 'freeze':
        with family.Resources() as resource: freeze(args.output.resolve())
        write(args.output/'freeze-resources.json', resource.data)
    else:
        if args.fixture is None: p.error('--fixture required for run')
        run(args.fixture.resolve(), args.output.resolve())
