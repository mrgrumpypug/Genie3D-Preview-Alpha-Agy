"""Frozen mixed-component arrangements; no inference or product integration."""
import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import sys

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
import trimesh
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.surfaces import assembly_v3 as assembly, autocorrect, intent
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.materials.observations import MaterialCamera, render_buffers
from scripts.diagnostics import surface_v3_organic_family_verify as family
from scripts.diagnostics.surface_v3_fidelity_verify import load_protocol as load_fidelity_protocol, CODE as FIDELITY_CODE
from scripts.diagnostics.surface_v3_representation_verify import read, write, sha, evaluator_agreement, sampled_error
from scripts.diagnostics.surface_v2_relief_verify import depth
from scripts.diagnostics.surface_v3_organic_verify import silhouette

PROFILE = ROOT/'docs/agent/SURFACE_V3_STAGE5C_PROFILE.json'
MECHANICAL = ROOT/'output/verification/surface-v3-stage3-20261112-final-a'
FIDELITY = ROOT/'output/verification/surface-v3-stage5b-final-20261112-a'
FIDELITY_PROTOCOL = ROOT/'output/verification/surface-v3-stage5b-protocol-20261112-a/protocol.json'
CODE = FIDELITY_CODE + ['genie3d_api/surfaces/assembly_v3.py', 'scripts/diagnostics/surface_v3_assembly_verify.py']


def save_mesh(path, mesh):
    np.savez(path, vertices=mesh.vertices, faces=mesh.faces)


def mesh32(mesh):
    return trimesh.Trimesh(np.asarray(mesh.vertices, np.float32).astype(float), mesh.faces, process=False)


def pose(parts, case, gap_fraction):
    widths = [float(m.extents[0]) for m in parts]; gap = max(max(m.extents) for m in parts)*gap_fraction
    centers = [m.bounds.mean(axis=0) for m in parts]
    shifts = [-widths[0]/2-gap/2, widths[1]/2+gap/2]
    outer = family.frame_matrix(case); frames = []
    for center, shift in zip(centers, shifts):
        frame = np.eye(4); frame[:3, 3] = np.array([shift, 0, 0])-center
        frames.append(outer@frame)
    return frames


def combine(meshes, frames):
    vertices = []; faces = []; offset = 0
    for mesh, frame in zip(meshes, frames):
        vertices.append(assembly.transform(mesh.vertices, frame)); faces.append(np.asarray(mesh.faces)+offset); offset += len(mesh.vertices)
    return trimesh.Trimesh(np.vstack(vertices), np.vstack(faces), process=False)


def build_case(case, profile, output, lookup):
    name = case['name']; root = output/name; root.mkdir()
    mech = MECHANICAL/case['mechanical']; mr = read(mech/'report.json'); receipt = read(mech/'candidate-receipt.json')
    ms = family.load_npz(mech/'source.npz'); mt = family.load_npz(mech/'evaluation-only-truth.npz')
    mb = intent.source_reference(ms); mg = intent.load(mech/'graph/intent.json', ms, mb)
    mp = read(MECHANICAL/'frozen-profile.json')
    mc = autocorrect.propose(ms, mg, mb, mp, feature_id=receipt['feature_id'])
    if mr['decision'] != 'correct' or not mr['evaluation']['passed'] or mr['graph_sha256'] != autocorrect.digest(mg.graph) or mc.receipt != receipt:
        raise ValueError('Mechanical source/graph/proposal/qualification changed')
    fixture, organic_case = lookup[case['organic']]; folder = fixture/case['organic']
    osource = family.load_npz(folder/'input.npz'); otruth = family.load_npz(folder/'truth.npz')
    ob = intent.source_reference(osource); og = intent.load(folder/'graph/intent.json', osource, ob)
    representation = read(FIDELITY/case['organic']/'representation.json'); organic_report = read(FIDELITY/case['organic']/'report.json')
    if not organic_report['qualified'] or sha(FIDELITY/case['organic']/'representation.json') != organic_report['representation_sha256']:
        raise ValueError('Organic qualification/envelope changed')
    organic_target = family.load_npz(FIDELITY/case['organic']/'candidate.npz')
    if geometry_hash(organic_target.vertices, organic_target.faces) != organic_report['candidate_sha256']:
        raise ValueError('Prior organic canonical target changed')
    frames = pose([ms, osource], case, profile['separated_gap_fraction'])
    source = combine([ms, osource], frames); truth = combine([mt, otruth], frames)
    nv, nf = len(ms.vertices), len(ms.faces)
    pieces = [assembly.component('mechanical', ms, mg, mb, list(range(nv)), list(range(nf)), frames[0],
                                dict(kind='cylinder', profile=mp, feature_id=receipt['feature_id'], receipt=receipt)),
              assembly.component('organic', osource, og, ob, list(range(nv, len(source.vertices))), list(range(nf, len(source.faces))), frames[1],
                                dict(kind='projected-subd', representation=representation))]
    binding = intent.source_reference(source)
    request = dict(schema=assembly.SCHEMA, version=1, source=binding, pieces=pieces, pins=[], result_sha256='0'*64,
                   semantics='experimental-multishell-source-relative-not-product-approval')
    assembly.validate(request, source, binding)
    with np.load(fixture/('family-'+organic_case['family'])/'cohorts.npz', allow_pickle=False) as data:
        organic_cohorts = {k: data[k].tolist() for k in ('core', 'collar')}
    local_to_assembly = frames[1]@np.array(read(folder/'frame.json'))
    local_source = family.transform_mesh(mesh32(source), np.linalg.inv(local_to_assembly))
    local_truth = family.load_npz(fixture/('family-'+organic_case['family'])/'truth-local.npz')
    camera = MaterialCamera.from_dict(read(folder/'camera.json')); fp = read(fixture/'profile.json')
    depths = {k: depth(local_source, local_truth, roi, size=fp['roi_grid_size']) for k, roi in fp['front_depth_rois'].items()}
    np.savez(root/'protected-depths.npz', **depths)
    local_assembly_truth = family.transform_mesh(truth, np.linalg.inv(local_to_assembly))
    np.save(root/'truth-mask.npy', render_buffers(local_assembly_truth, camera)[0] > 0)
    np.save(root/'body-mask.npy', np.load(folder/'body-mask.npy', allow_pickle=False))
    metadata = dict(name=name, organic_to_assembly=local_to_assembly.tolist(), local_truth=dict(vertices=local_truth.vertices.tolist(), faces=local_truth.faces.tolist()),
                    camera=read(folder/'camera.json'), depth_rois=fp['front_depth_rois'], roi_size=fp['roi_grid_size'],
                    mechanical=dict(core=receipt['core_vertices'], collar=receipt['collar_vertices'], vertex_offset=0, prior_radius_error=mr['evaluation']['radius_relative_error'], prior_axis_error=mr['evaluation']['axis_error_degrees']),
                    organic=dict(**organic_cohorts, vertex_offset=nv), original_artifacts={str(mech/'report.json'): sha(mech/'report.json'),
                    str(FIDELITY/case['organic']/'report.json'): sha(FIDELITY/case['organic']/'report.json')})
    write(root/'metadata.json', metadata)
    intent._atomic(root/'request.json', intent._json(request, assembly.MAX_BYTES))
    save_mesh(root/'source.npz', source); save_mesh(root/'truth.npz', truth)
    save_mesh(root/'qualified-target.npz', combine([mc.mesh, organic_target], frames))
    audits = family.audit_pair(source, root/'input-audits')
    write(root/'input-gate.json', audits)
    print(json.dumps(dict(phase='source-audit', name=name, valid=family.input_gate(audits))), flush=True)
    return source, request, mc


def mutation(kind, request):
    request = copy.deepcopy(request)
    if kind == 'overlapping-permissions':
        duplicate = copy.deepcopy(request['pieces'][0]); duplicate['id'] = 'duplicate'; request['pieces'].append(duplicate)
    elif kind == 'global-pin-conflict':
        request['pins'] = [request['pieces'][0]['operation']['receipt']['core_vertices'][0]]
    elif kind == 'off-source-hard-target':
        piece = request['pieces'][0]; graph = piece['intent']['graph']; vertex = piece['operation']['receipt']['core_vertices'][0]
        region = next(r for r in graph['regions'] if vertex in json.loads(piece['intent']['artifacts'][r['support']])['vertices'])
        graph['constraints'].append(dict(id='off-source-negative', kind='fixed-position', target=region['id'], hard=True, priority=1000, author='declared negative', residual='position-minus-target',
            units='source-local', tolerance=dict(value=0, provenance='exact-source-index'), vertex=vertex, position=(np.array(piece['source']['vertices'][vertex])+[.001, 0, 0]).tolist()))
    elif kind == 'stale-parent':
        request['source']['geometry_sha256'] = '0'*64
    elif kind == 'stale-child':
        request['pieces'][0]['binding']['geometry_sha256'] = '0'*64
    elif kind == 'invalid-transform':
        request['pieces'][0]['local_to_parent'][0][0] *= 1.1
    else:
        raise ValueError('Unknown declared assembly negative')
    return request


def freeze(output):
    profile = read(PROFILE); fidelity_protocol = load_fidelity_protocol(FIDELITY_PROTOCOL)
    lookup = {}
    for item in fidelity_protocol['inputs']:
        fixture = Path(item['fixture']); family.load_fixture(fixture)
        lookup.update({c['name']: (fixture, c) for c in item['cases']})
    output.mkdir(parents=True, exist_ok=False)
    write(output/'profile.json', profile)
    code_hashes = {f: sha(ROOT/f) for f in CODE}; built = []
    with family.Resources() as resources:
        for case in profile['cases']:
            built.append(build_case(case, profile, output, lookup))
        source, request, mc = built[0]; piece = request['pieces'][0]
        ids = np.array(mc.receipt['core_vertices']); frame = np.array(piece['local_to_parent'])
        local = family.load_npz(MECHANICAL/profile['cases'][0]['mechanical']/'source.npz')
        displacement = mc.mesh.vertices[ids]-local.vertices[ids]
        radial = mc.mesh.vertices[ids]-np.array(mc.receipt['fit']['center']); axis = np.array(mc.receipt['fit']['axis']); radial -= (radial@axis)[:, None]*axis
        outward = ids[np.einsum('ij,ij->i', displacement, radial) > 0]
        lengths = np.linalg.norm(mc.mesh.vertices[outward]-local.vertices[outward], axis=1)
        outward = outward[np.argsort(lengths)[-64:]]
        endpoints = assembly.transform(mc.mesh.vertices[outward], frame)
        _, distance, _ = trimesh.proximity.closest_point(source, endpoints)
        outside = ~source.contains(endpoints)
        if not outside.any():
            raise ValueError('Declared contact construction has no outside endpoint; retain failure')
        pick = int(np.argmax(np.where(outside, distance, -1)))
        center = endpoints[pick]; radius = float(distance[pick]*profile['contact_obstacle_radius_clearance_fraction'])
        obstacle = trimesh.creation.icosphere(subdivisions=1, radius=radius); obstacle.vertices += center
        contact = trimesh.Trimesh(np.vstack([source.vertices, obstacle.vertices]), np.vstack([source.faces, obstacle.faces+len(source.vertices)]), process=False)
        contact_request = copy.deepcopy(request); contact_request['source'] = intent.source_reference(contact)
        root = output/'transition-contact'; root.mkdir()
        save_mesh(root/'source.npz', contact)
        intent._atomic(root/'request.json', intent._json(contact_request, assembly.MAX_BYTES))
        audits = family.audit_pair(contact, root/'input-audits'); write(root/'input-gate.json', audits)
        write(root/'construction.json', dict(mechanical_vertex=int(outward[pick]), radius=radius, clearance=float(distance[pick]), center=center.tolist(), source_valid=family.input_gate(audits)))
        print(json.dumps(dict(phase='contact-source-audit', valid=family.input_gate(audits), radius=radius)), flush=True)
    manifest = dict(schema='genie.stage5c-fixture', version=1, profile_sha256=assembly.digest(profile), code_sha256=code_hashes,
                    assets={str(p.relative_to(output)).replace('\\', '/'): sha(p) for p in output.rglob('*') if p.is_file()}, resources=resources.data,
                    scope=profile['scope'])
    write(output/'fixture.json', manifest)
    print(json.dumps(dict(frozen=True, fixture_sha256=sha(output/'fixture.json'), resources=resources.data)), flush=True)


def load_fixture(path):
    manifest = read(path/'fixture.json')
    if manifest.get('schema') != 'genie.stage5c-fixture' or manifest.get('version') != 1:
        raise ValueError('Unsupported assembly fixture')
    for f, h in manifest['code_sha256'].items():
        if sha(ROOT/f) != h:
            raise ValueError('Frozen assembly implementation changed: '+f)
    for f, h in manifest['assets'].items():
        if sha(path/f) != h:
            raise ValueError('Frozen assembly input changed: '+f)
    profile = read(path/'profile.json')
    if assembly.digest(profile) != manifest['profile_sha256']:
        raise ValueError('Frozen assembly profile changed')
    return profile, manifest


def refreeze(fixture, output):
    """Preserve old results and reuse identical inputs after a contract repair.

    Old implementation hashes intentionally differ; verify every old input and
    profile instead, copy without overwrite, then bind the new implementation.
    No source geometry, parameters or quality gates are regenerated or tuned.
    """
    previous = read(fixture/'fixture.json')
    if previous.get('schema') != 'genie.stage5c-fixture' or previous.get('version') != 1:
        raise ValueError('Unsupported previous fixture')
    if assembly.digest(read(fixture/'profile.json')) != previous['profile_sha256'] or read(PROFILE) != read(fixture/'profile.json'):
        raise ValueError('Cannot change profile during contract-only refreeze')
    for f, h in previous['assets'].items():
        if not (fixture/f).resolve().is_relative_to(fixture.resolve()) or sha(fixture/f) != h:
            raise ValueError('Previous frozen input changed')
    output.mkdir(parents=True, exist_ok=False)
    for f in previous['assets']:
        target = output/f
        if not target.resolve().is_relative_to(output.resolve()):
            raise ValueError('Invalid fixture asset path')
        target.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(fixture/f, target)
    manifest = {**previous, 'code_sha256': {f: sha(ROOT/f) for f in CODE}, 'previous_fixture_sha256': sha(fixture/'fixture.json'),
                'refreeze_reason': 'Global propagation of explicit annotation protection; inputs/profile/gates byte-unchanged'}
    write(output/'fixture.json', manifest)
    load_fixture(output)
    print(json.dumps(dict(fixture_sha256=sha(output/'fixture.json'), identical_input_assets=len(previous['assets']))), flush=True)


def execute(folder, output, *, expected_rejection=False, request=None):
    source = family.load_npz(folder/'source.npz'); binding = intent.source_reference(source)
    request = request if request is not None else read(folder/'request.json')
    output.mkdir(parents=True, exist_ok=False); start = geometry_hash(source.vertices, source.faces); requested = assembly.digest(request)
    report = dict(name=output.name, qualified=False, choice='preserve-source', source_sha256=start, expected_rejection=expected_rejection)
    try:
        assembly.validate(request, source, binding)
        value, candidate, receipt = assembly.propose(source, binding, request['pieces'], request['pins'], output/'proposal')
        assembly.save(output/'assembly.json', value, source, binding)
        loaded = assembly.load(output/'assembly.json', source, binding)
        restored, _ = assembly.restore(loaded, source, binding, output/'restored')
        validation = assembly.qualify(loaded, source, binding, candidate, output/'validation')
        candidate.export(output/'candidate.glb'); save_mesh(output/'candidate.npz', candidate)
        exported = load_mesh((output/'candidate.glb').read_bytes()); source32 = mesh32(source)
        eligible = np.array(receipt['eligible_vertices'], dtype=int); locked = np.array(receipt['locked_vertices'], dtype=int)
        outside = np.setdiff1d(np.arange(len(source.vertices)), eligible)
        exact = bool(np.array_equal(candidate.vertices, restored.vertices) and np.array_equal(exported.faces, source.faces) and
                     np.array_equal(exported.vertices[locked], source32.vertices[locked]) and np.array_equal(exported.vertices[outside], source32.vertices[outside]))
        report.update(validation=validation, exact_roundtrip_export=exact, candidate_sha256=value['result_sha256'], envelope_sha256=sha(output/'assembly.json'), eligible=len(eligible))
        if not expected_rejection:
            metadata = read(folder/'metadata.json'); truth = family.load_npz(folder/'truth.npz'); errors = {}
            floor = float(np.linalg.norm(source.vertices-source32.vertices, axis=1).max())
            for label in ('mechanical', 'organic'):
                errors[label] = {}
                for cohort in ('core', 'collar'):
                    ids = np.array(metadata[label][cohort], dtype=int)+metadata[label]['vertex_offset']
                    before = np.linalg.norm(source.vertices[ids]-truth.vertices[ids], axis=1); after = np.linalg.norm(exported.vertices[ids]-truth.vertices[ids], axis=1)
                    b = float(np.sqrt(np.mean(before**2))); a = float(np.sqrt(np.mean(after**2)))
                    errors[label][cohort] = dict(before_rms=b, after_rms=a, reduction=1-a/b)
            quality = all(e['core']['reduction'] >= .5 and e['collar']['after_rms'] <= e['collar']['before_rms']+floor for e in errors.values())
            dimension = metadata['mechanical']['prior_radius_error'] <= .01 and metadata['mechanical']['prior_axis_error'] <= .5
            inverse = np.linalg.inv(np.array(metadata['organic_to_assembly']))
            local_candidate = family.transform_mesh(exported, inverse); local_source = family.transform_mesh(source32, inverse)
            local_truth = trimesh.Trimesh(metadata['local_truth']['vertices'], metadata['local_truth']['faces'], process=False)
            with np.load(folder/'protected-depths.npz', allow_pickle=False) as depths:
                detail = {k: bool(np.array_equal(depths[k], depth(local_candidate, local_truth, roi, size=metadata['roi_size']))) for k, roi in metadata['depth_rois'].items()}
            camera = MaterialCamera.from_dict(metadata['camera']); mask = np.load(folder/'truth-mask.npy', allow_pickle=False); body = np.load(folder/'body-mask.npy', allow_pickle=False)
            reference = dict(source=silhouette(local_source, camera, mask, body), candidate=silhouette(local_candidate, camera, mask, body))
            reference_ok = all(reference['candidate'][k]['iou'] >= reference['source'][k]['iou'] for k in ('whole', 'body'))
            profile = read(ROOT/'docs/agent/SURFACE_V3_STAGE5_PROFILE.json')
            target = family.load_npz(folder/'qualified-target.npz')
            samples = sampled_error(source, exported, truth, target, profile)
            sample_ok = all(s['candidate_truth']['rms'] <= s['source_truth']['rms']+floor and s['candidate_target']['maximum'] <= floor*2+max(source.extents)*1e-12 for s in samples.values())
            organic_doc = value['pieces'][1]['operation']['representation']['base']['surface']
            evaluator = evaluator_agreement(organic_doc, output)
            qualified = bool(validation['structurally_qualified'] and exact and quality and dimension and all(detail.values()) and reference_ok and sample_ok and all(e['passed'] for e in evaluator.values()))
            report.update(qualified=qualified, choice='review-mixed-assembly' if qualified else 'preserve-source', errors=errors, quality=quality,
                          mechanical_dimension_passed=bool(dimension), detail_exact=detail, reference=reference, reference_passed=reference_ok,
                          samples=samples, sampled_passed=sample_ok, evaluator=evaluator)
    except (ValueError, RuntimeError) as error:
        report['rejection_reason'] = str(error)
    if expected_rejection:
        reasons = {'overlapping-permissions': 'overlapping eligible', 'global-pin-conflict': 'global hard source lock',
                   'off-source-hard-target': 'off-source hard target', 'stale-parent': 'stale parent',
                   'stale-child': 'stale assembly source binding', 'invalid-transform': 'uniform rigid transform'}
        if output.name == 'transition-contact':
            v = report.get('validation', {})
            report['expected_rejection_passed'] = bool(not v.get('structurally_qualified', True) and not v.get('separation', {}).get('passed', True) and
                all(v.get('audits', {}).get(k, {}).get('no_detected_defects', False) for k in ('source', 'source_float32')) and
                any(not v.get('audits', {}).get(k, {}).get('no_detected_defects', True) for k in ('candidate', 'candidate_float32')))
        else:
            report['expected_rejection_passed'] = reasons[output.name] in report.get('rejection_reason', '')
        report['choice'] = 'preserve-source' if report['expected_rejection_passed'] else 'unexpected-proposal'
    delivered = source if expected_rejection or report['choice'] == 'preserve-source' else candidate
    save_mesh(output/'delivered.npz', delivered)
    report['delivered_sha256'] = geometry_hash(delivered.vertices, delivered.faces)
    if report['choice'] == 'preserve-source' and report['delivered_sha256'] != start:
        raise AssertionError('Rejected assembly did not preserve exact source')
    if geometry_hash(source.vertices, source.faces) != start or assembly.digest(request) != requested:
        raise AssertionError('Assembly source/request mutated')
    report['source_request_immutable'] = True; write(output/'report.json', report)
    print(json.dumps(dict(name=output.name, qualified=report['qualified'], rejection=report.get('expected_rejection_passed'), reason=report.get('rejection_reason'))), flush=True)
    return report


def run(fixture, output):
    profile, manifest = load_fixture(fixture); output.mkdir(parents=True, exist_ok=False)
    cases = []; negatives = []
    with family.Resources() as resources:
        for case in profile['cases']:
            folder = fixture/case['name']
            if not family.input_gate(read(folder/'input-gate.json')):
                raise ValueError('Invalid positive source retained; assembly benchmark fails')
            cases.append(execute(folder, output/case['name']))
        baseline = fixture/profile['cases'][0]['name']; request = read(baseline/'request.json')
        for negative in profile['negatives']:
            if negative == 'transition-contact':
                folder = fixture/negative
                if not family.input_gate(read(folder/'input-gate.json')):
                    raise ValueError('Contact negative source is invalid; cannot claim induced-contact rejection')
                negatives.append(execute(folder, output/negative, expected_rejection=True))
            else:
                negatives.append(execute(baseline, output/negative, expected_rejection=True, request=mutation(negative, request)))
    summary = dict(schema='genie.stage5c-result', version=1, fixture_sha256=sha(fixture/'fixture.json'), cases=cases, negatives=negatives,
                   qualified=sum(c['qualified'] for c in cases), total=len(cases), negative_passed=sum(n['expected_rejection_passed'] for n in negatives),
                   scoped_qualified=bool(all(c['qualified'] for c in cases) and all(n['expected_rejection_passed'] for n in negatives)),
                   resources=resources.data, code_sha256=manifest['code_sha256'], product_approved=False, scope=profile['scope'])
    write(output/'report.json', summary)
    print(json.dumps({k: summary[k] for k in ('qualified', 'total', 'negative_passed', 'scoped_qualified', 'resources')}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('action', choices=['freeze', 'refreeze', 'run']); parser.add_argument('--fixture', type=Path); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'freeze':
        freeze(args.output)
    else:
        if args.fixture is None:
            parser.error('--fixture required')
        if args.action == 'refreeze':
            refreeze(args.fixture, args.output)
        else:
            run(args.fixture, args.output)
