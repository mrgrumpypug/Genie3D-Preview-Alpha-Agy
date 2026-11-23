"""Frozen Stage5h rest-fixed source-plus-detail experiment. No app integration."""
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
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from genie3d_api.surfaces import detail_atlas_v3 as atlas, representation_v3 as base
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.autocorrect import digest
from genie3d_api.surfaces.document import load_mesh
from scripts.diagnostics import surface_v3_atlas_verify as prior, surface_v3_organic_family_verify as family, surface_v3_real_verify as real
from scripts.diagnostics.surface_v3_representation_verify import read, write, sha, evaluator_agreement, sampled_error
from scripts.diagnostics.surface_v3_organic_verify import region_error
frozen_case, protection = prior.frozen_case, prior.protection
OLD = ROOT/'output/verification/surface-v3-stage5e-fixture-20261112-a'
PROFILE = ROOT/'docs/agent/SURFACE_V3_STAGE5H_PROFILE.json'
AUTHOR = ROOT/'docs/agent/SURFACE_V3_STAGE5G_PROFILE.json'
CODE = prior.CODE + ['genie3d_api/surfaces/authored_subdivision_v3.py', 'genie3d_api/surfaces/prior_regularized_v3.py', 'genie3d_api/surfaces/regularized_atlas_v3.py', 'genie3d_api/surfaces/detail_atlas_v3.py', 'scripts/diagnostics/surface_v3_detail_atlas_verify.py', 'tests/test_surface_detail_atlas.py']


def freeze(output):
    previous = prior.load_fixture(OLD)
    output.mkdir(parents=True, exist_ok=False)
    for name in ('profile.json', 'representation-profile.json', 'projection-profile.json'):
        shutil.copyfile(OLD/name, output/name)
    hp, ap = read(PROFILE), read(AUTHOR)
    atlas.validate_profile(hp)
    write(output/'detail-profile.json', hp); write(output/'authoring-profile.json', ap)
    objects = deepcopy(previous['objects'])
    for case in previous['cases']:
        name = case['name']; folder = output/name
        shutil.copytree(OLD/name, folder)
        source, binding, graph, ann, pp = frozen_case(folder)
        rp = read(output/'representation-profile.json')
        prefix = 'panda' if name == 'panda-body' else 'other'
        rp.update(cells_per_axis=hp[prefix+'_cells'], ridge=hp[prefix+'_ridge'])
        write(folder/'representation-profile.json', rp)
        print('source-detail-base '+name, flush=True)
        rest = atlas.build_rest(source, graph, binding, ann, pp, read(folder/'planning.json'), rp, ap, read(output/'profile.json'), hp, output/('source-plan-'+name))
        write(folder/'rest.json', rest)
        objects[name].update(planned=len(rest['planning']), bases=len(rest['patches']), abstentions=rest['abstentions'], source_only=True)
        for file in ('input.npz','input.glb','target.npz','target-receipt.json','annotation.json','binding.json','cohorts.npz'):
            if (OLD/name/file).exists() and sha(folder/file) != sha(OLD/name/file): raise ValueError('Original frozen asset changed: '+name+'/'+file)
        print(dict(name=name, **objects[name]), flush=True)
    assets = {str(f.relative_to(output)).replace('\\','/'): sha(f) for f in output.rglob('*') if f.is_file()}
    write(output/'fixture.json', dict(schema='genie.detail-atlas-fixture', version=1, prior_fixture_sha256=sha(OLD/'fixture.json'), cases=previous['cases'], objects=objects,
        assets_sha256=assets, code_sha256={f: sha(ROOT/f) for f in CODE}, host_ram_reserve_bytes=0,
        scope='Four retained regressions, rest-fixed transport only; no fresh, compression, new denoising, real-quality or product approval'))
    print(dict(fixture_sha256=sha(output/'fixture.json')), flush=True)


def load_fixture(folder):
    value = read(folder/'fixture.json')
    if value['schema'] != 'genie.detail-atlas-fixture' or value['version'] != 1: raise ValueError('Unsupported detail fixture')
    for f, h in value['assets_sha256'].items():
        if sha(folder/f) != h: raise ValueError('Frozen detail asset changed: '+f)
    for f, h in value['code_sha256'].items():
        if sha(ROOT/f) != h: raise ValueError('Frozen detail code changed: '+f)
    return value


def run_case(fixture, output, case, manifest):
    name = case['name']; folder = fixture/name; root = output/name; root.mkdir(); print('fit '+name, flush=True)
    source, binding, graph, ann, pp = frozen_case(folder); target = family.load_npz(folder/'target.npz')
    rp=read(folder/'representation-profile.json')
    record = dict(name=name, kind=case['kind'], qualified=False, structurally_qualified=False, real_quality_approved=False, product_approved=False,
                  choice='preserve-source', stage='input', source_sha256=binding['geometry_sha256'], graph_sha256=digest(graph.graph))
    start_source, start_graph = record['source_sha256'], record['graph_sha256']
    try:
        if not manifest['objects'][name]['input_valid']: raise ValueError('Original source native audit failed')
        record['stage'] = 'atlas-fit'
        value, candidate, report = atlas.author(read(folder/'rest.json'), source, graph, binding, root/'fit')
        if report['target_sha256'] != geometry_hash(target.vertices, target.faces): raise ValueError('Recomputed organic target changed from original frozen target')
        record['fit'] = report; record['patches'] = len(value['rest']['patches']); record['abstentions'] = value['rest']['abstentions']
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
        selected = sorted(value['rest']['patches'], key=lambda p: p['id']); selected = [selected[0], selected[-1]] if len(selected) > 1 else selected
        record['evaluator'] = {}
        for patch in selected:
            child_root = root/('evaluator-'+patch['id']); child_root.mkdir()
            record['evaluator'][patch['id']] = evaluator_agreement(patch['surface'], child_root)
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
            attempt = read(root/'fit/attempt.json'); record['fit'] = attempt['report']; record['abstentions'] = attempt['representation']['rest']['abstentions']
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
    path = output/'panda-body/atlas.json'
    attempt = output/'panda-body/fit/attempt.json'
    if not path.exists() and not attempt.exists():
        return [dict(name='typed-negative-controls', passed=False, not_run='No typed panda candidate was authored; see case failure', source_delivered_exact=sha(output/'panda-body/delivered.glb') == sha(folder/'source.glb'))]
    value = read(path) if path.exists() else read(attempt)['representation']
    rows = []
    for name in ('coverage', 'global-permission', 'stale-source', 'residual', 'cage-edit', 'detail-delta', 'kernel-receipt', 'mapping'):
        root = output/('negative-'+name); root.mkdir(); changed = deepcopy(value)
        rest = changed['rest']; patch = rest['patches'][0]
        if name == 'coverage':
            rest['patches'] = []; rest['abstentions'] = [dict(id=s['id'], reason='declared missing support') for s in rest['planning']]
            for row in rest['comparison']:
                row['selected'] = None
                for option in row['options']: option['passed'] = False
            changed['detail_fields'] = []; expected = 'coverage/overlap/seam/movement/target'
        elif name == 'global-permission':
            extra = next(i for i in range(len(source.vertices)) if i not in set(rest['annotation']['allowed_vertices']))
            rest['planning'][0]['allowed_vertices'] = sorted(set(rest['planning'][0]['allowed_vertices']+[extra])); expected = 'global permissions'
        elif name == 'stale-source': rest['source']['geometry_sha256'] = '0'*64; expected = 'stale detail source/graph'
        elif name == 'residual':
            patch['residual'][0][0] += .01
            patch['residual_sha256'] = atlas.prior.array_hash(np.array(patch['residual'])); expected = 'source residual replay'
        elif name == 'cage-edit': patch['surface']['points'][0][2] += .01; expected = 'rest cage changed'
        elif name == 'detail-delta':
            row = changed['detail_fields'][0]; row['delta'][0][0] += .01; row['delta_sha256'] = atlas.prior.array_hash(np.array(row['delta'])); expected = 'differs from source kernel replay'
        elif name == 'kernel-receipt': changed['detail_receipt']['candidate_sha256'] = '0'*64; expected = 'unauthorized detail kernel receipt'
        else: patch['mapping']['locations'][0][1] += .001; expected = 'corrupt detail mapping'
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
    report = dict(schema='genie.detail-atlas-results', version=1, fixture_sha256=sha(fixture/'fixture.json'), cases=reports, negatives=controls,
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
