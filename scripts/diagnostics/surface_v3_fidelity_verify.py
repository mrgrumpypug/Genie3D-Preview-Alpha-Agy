"""Stage5b frozen regression and fresh-control qualification; no product changes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
import trimesh
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.surfaces import fidelity_v3 as rep, intent, representation_v3 as base
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.autocorrect import digest
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.materials.observations import MaterialCamera
from scripts.diagnostics import surface_v3_organic_family_verify as family
from scripts.diagnostics.surface_v3_organic_verify import region_error, silhouette
from scripts.diagnostics.surface_v2_relief_verify import depth
from scripts.diagnostics.surface_v3_representation_verify import read, write, sha, assembly, evaluator_agreement, sampled_error, CODE as BASE_CODE

CODE = BASE_CODE + ['genie3d_api/surfaces/fidelity_v3.py', 'scripts/diagnostics/surface_v3_fidelity_verify.py',
                   *family.ENGINE_FILES, 'scripts/diagnostics/surface_v3_organic_family_verify.py']


def freeze(fixture, targets, fresh_fixture, fresh_targets, output):
    profile = read(ROOT/'docs/agent/SURFACE_V3_STAGE5_PROFILE.json'); base.validate_profile(profile)
    projection = read(ROOT/'docs/agent/SURFACE_V3_STAGE5B_PROFILE.json'); rep.validate_profile(projection)
    inputs = []
    for kind, source, results in [('regression', fixture, targets), ('fresh-heldout', fresh_fixture, fresh_targets)]:
        pp, _, _ = family.load_fixture(source)
        bound = {}
        for case in pp['cases']:
            folder = results/case['name']; report = read(folder/'report.json')
            receipt = read(folder/'candidate-receipt.json'); target = family.load_npz(folder/'candidate.npz')
            if not report['qualified'] or report['proposal']['candidate_sha256'] != geometry_hash(target.vertices, target.faces) or receipt['candidate_sha256'] != report['proposal']['candidate_sha256']:
                raise ValueError('Upstream target failed qualification or binding; retain failed control, do not fit')
            bound[case['name']] = {f: sha(folder/f) for f in ('report.json', 'candidate-receipt.json', 'candidate.npz')}
        inputs.append(dict(kind=kind, fixture=str(source.resolve()), targets=str(results.resolve()), fixture_sha256=sha(source/'fixture.json'),
                           cases=pp['cases'], target_sha256=bound))
    if len(inputs[0]['cases']) != 6 or {c['seed'] for c in inputs[1]['cases']} != {651373, 762401}:
        raise ValueError('Declared six regressions/two fresh seeds required')
    output.mkdir(parents=True, exist_ok=False)
    protocol = dict(schema='genie.stage5b-protocol', version=1, profile=profile, projection_profile=projection, inputs=inputs,
                    code_sha256={f: sha(ROOT/f) for f in CODE}, scope='six retained regressions plus two preregistered fresh held-outs; unchanged quality gates')
    write(output/'protocol.json', protocol)
    print(json.dumps(dict(protocol_sha256=sha(output/'protocol.json'), cases=8)), flush=True)


def load_protocol(path):
    p = read(path)
    if p.get('schema') != 'genie.stage5b-protocol' or p.get('version') != 1:
        raise ValueError('Unsupported Stage5b protocol')
    base.validate_profile(p['profile']); rep.validate_profile(p['projection_profile'])
    for f, h in p['code_sha256'].items():
        if sha(ROOT/f) != h:
            raise ValueError('Frozen Stage5b code changed: '+f)
    for item in p['inputs']:
        source = Path(item['fixture']); results = Path(item['targets'])
        family.load_fixture(source)
        if sha(source/'fixture.json') != item['fixture_sha256']:
            raise ValueError('Stage5b fixture changed')
        for name, assets in item['target_sha256'].items():
            for f, h in assets.items():
                if sha(results/name/f) != h:
                    raise ValueError('Stage5b target changed')
    return p


def run_case(protocol, fixture, targets, output, case):
    name = case['name']; folder = fixture/name; root = output/name; root.mkdir()
    source = family.load_npz(folder/'input.npz'); truth = family.load_npz(folder/'truth.npz')
    target = family.load_npz(targets/name/'candidate.npz'); binding = intent.source_reference(source)
    graph = intent.load(folder/'graph/intent.json', source, binding)
    ann = read(folder/'annotation.json'); pp = read(fixture/'engine-profile.json'); profile = protocol['profile']
    start_source = geometry_hash(source.vertices, source.faces); start_graph = digest(graph.graph)
    record = dict(name=name, stage4c_split=case['split'], stage5b_split=case['stage5b_split'], qualified=False, choice='preserve-source', source_sha256=start_source)
    try:
        value, candidate, report = rep.fit(source, graph, binding, ann, pp, target, read(folder/'frame.json'), profile, protocol['projection_profile'], root/'fit')
        rep.save(root/'representation.json', value, source, graph, binding)
        loaded = rep.load(root/'representation.json', source, graph, binding)
        restored, _ = rep.restore(loaded, source, graph, binding, root/'restored-basis')
        candidate.export(root/'candidate.glb')
        np.savez(root/'candidate.npz', vertices=candidate.vertices, faces=candidate.faces)
        exported = load_mesh((root/'candidate.glb').read_bytes()); source32 = load_mesh((folder/'input.glb').read_bytes())
        layout, ids = base._permissions(source, graph, binding, ann, pp, lambda: None); locked = layout['weights'] == 0
        exact = bool(np.array_equal(restored.vertices, candidate.vertices) and np.array_equal(candidate.vertices[locked], source.vertices[locked]) and
                     np.array_equal(exported.vertices[locked], source32.vertices[locked]) and np.array_equal(exported.faces, source.faces))
        structural = assembly(source, candidate, root/'assembly')
        evaluator = evaluator_agreement(value['base']['surface'], root)
        with np.load(fixture/('family-'+case['family'])/'cohorts.npz', allow_pickle=False) as data:
            cohorts = dict(core=data['core'], collar=data['collar'])
        errors = {}
        for label, cohort in cohorts.items():
            before = region_error(source, truth, cohort); after = region_error(exported, truth, cohort)
            errors[label] = dict(before=before, after=after, reduction=1-after['rms']/before['rms'])
        samples = sampled_error(source, exported, truth, target, profile)
        local = family.transform_mesh(exported, np.linalg.inv(np.array(read(folder/'frame.json'))))
        local_source = family.transform_mesh(source32, np.linalg.inv(np.array(read(folder/'frame.json'))))
        local_truth = family.load_npz(fixture/('family-'+case['family'])/'truth-local.npz')
        family_profile = read(fixture/'profile.json'); detail = {}
        with np.load(folder/'detail-depths.npz', allow_pickle=False) as depths:
            for label, roi in family_profile['front_depth_rois'].items():
                detail[label] = bool(np.array_equal(depths[label], depth(local, local_truth, roi, size=family_profile['roi_grid_size'])))
        camera = MaterialCamera.from_dict(read(folder/'camera.json'))
        mask = np.load(folder/'truth-mask.npy', allow_pickle=False); body = np.load(folder/'body-mask.npy', allow_pickle=False)
        silhouettes = dict(source=silhouette(local_source, camera, mask, body), candidate=silhouette(local, camera, mask, body))
        reference = all(silhouettes['candidate'][label]['iou'] >= silhouettes['source'][label]['iou'] for label in ('whole', 'body'))
        floor = float(np.linalg.norm(source.vertices-source32.vertices, axis=1).max())
        quality = bool(errors['core']['reduction'] >= profile['minimum_core_truth_reduction'] and errors['collar']['after']['rms'] <= errors['collar']['before']['rms']+floor)
        sampled = bool(all(s['candidate_target']['rms'] <= max(source.extents)*profile['maximum_target_rms_extent_fraction'] and s['candidate_truth']['rms'] <= s['source_truth']['rms']+floor for s in samples.values()))
        qualified = bool(exact and structural['passed'] and all(e['passed'] for e in evaluator.values()) and quality and sampled and all(detail.values()) and reference)
        record.update(qualified=qualified, choice='review-local-representation' if qualified else 'preserve-source', fit=report, exact_roundtrip_locks_topology=exact,
                      assembly=structural, evaluator=evaluator, errors=errors, samples=samples, quality=quality, sampled_passed=sampled,
                      detail_exact=detail, silhouettes=silhouettes, reference_passed=reference, candidate_sha256=value['result_sha256'], representation_sha256=sha(root/'representation.json'))
    except (ValueError, RuntimeError, subprocess.SubprocessError) as error:
        record['failure'] = str(error)
    if geometry_hash(source.vertices, source.faces) != start_source or digest(graph.graph) != start_graph:
        raise AssertionError('Source/graph mutated')
    record['source_graph_immutable'] = True
    write(root/'report.json', record)
    print(json.dumps(dict(name=name, qualified=record['qualified'], failure=record.get('failure'), core_reduction=record.get('errors', {}).get('core', {}).get('reduction'))), flush=True)
    return record


def run(protocol_path, output):
    protocol = load_protocol(protocol_path)
    output.mkdir(parents=True, exist_ok=False); write(output/'protocol.json', protocol)
    reports = []; negatives = []
    with family.Resources() as resources:
        for item in protocol['inputs']:
            fixture, targets = Path(item['fixture']), Path(item['targets'])
            for case in item['cases']:
                reports.append(run_case(protocol, fixture, targets, output, {**case, 'stage5b_split': item['kind']}))
            # Retained invalid inputs must never reach fitting/projection.
            pp = read(fixture/'profile.json')
            for negative in pp['invalid_controls']:
                frozen = read(fixture/negative['name']/'fixture-negative.json')
                negatives.append(dict(fixture_kind=item['kind'], name=negative['name'], expected_rejection_passed=not family.input_gate(frozen['input_audits']),
                                      fit_invoked=False, source_sha256=frozen['source_sha256']))
    summary = dict(schema='genie.stage5b-qualification', version=1, protocol_sha256=sha(protocol_path), qualified=sum(r['qualified'] for r in reports),
                   total=len(reports), fresh_qualified=sum(r['qualified'] for r in reports if r['stage5b_split']=='fresh-heldout'), cases=reports,
                   negatives=negatives, resources=resources.data, product_approved=False,
                   scoped_qualified=bool(all(r['qualified'] for r in reports) and all(n['expected_rejection_passed'] for n in negatives)),
                   scope='local explicit-chart analytic controls only; real-panda/nonuniform mesh/automatic charts/browser integration unapproved')
    write(output/'report.json', summary)
    print(json.dumps({k: summary[k] for k in ('qualified', 'total', 'fresh_qualified', 'scoped_qualified', 'resources')}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); sub = parser.add_subparsers(dest='mode', required=True)
    f = sub.add_parser('freeze')
    for name in ('fixture', 'targets', 'fresh-fixture', 'fresh-targets', 'output'):
        f.add_argument('--'+name, type=Path, required=True)
    r = sub.add_parser('run'); r.add_argument('--protocol', type=Path, required=True); r.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.mode == 'freeze':
        freeze(args.fixture, args.targets, args.fresh_fixture, args.fresh_targets, args.output)
    else:
        run(args.protocol, args.output)
