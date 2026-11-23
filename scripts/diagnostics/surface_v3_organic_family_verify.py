"""Preregistered analytic organic truth family; unchanged Stage4b solver.

Fixture construction/audits happen before correction. Clean truth, shape labels,
noise parameters and reference frames are never supplied to the engine.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import threading
import time

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
import psutil
import trimesh
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from genie3d_api.surfaces import intent, organic_v3
from genie3d_api.surfaces.analysis_v3 import analyze, geometry_hash
from genie3d_api.surfaces.autocorrect import digest
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.validity_v2 import audit_mesh
from genie3d_api.materials.observations import MaterialCamera, look_at_camera, render_buffers, render_preview
from scripts.diagnostics.surface_v2_relief_verify import depth, retention
from scripts.diagnostics.surface_v3_organic_verify import region_error, sha, silhouette

PROFILE = Path('docs/agent/SURFACE_V3_STAGE4C_PROFILE.json')
ENGINE_FILES = ('genie3d_api/surfaces/organic_v3.py', 'genie3d_api/surfaces/autocorrect.py',
                'genie3d_api/surfaces/analysis_v3.py', 'genie3d_api/surfaces/intent.py')


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')


def asset(root, name):
    if not isinstance(name, str) or Path(name).is_absolute() or not (root / name).resolve().is_relative_to(root.resolve()):
        raise ValueError('Fixture asset escapes its root')
    return root / name


def verify_assets(root, hashes):
    for name, value in hashes.items():
        if sha(asset(root, name)) != value:
            raise ValueError('Frozen asset changed: ' + name)


def validate_profile(profile):
    if profile.get('schema') != 'genie.organic-experiment-profile' or type(profile.get('version')) is not int or profile['version'] != 1:
        raise ValueError('Unsupported family profile')
    organic_v3._policy(profile)
    if profile['controls']['minimum_frozen_core_truth_rms_reduction'] != .5:
        raise ValueError('Version1 family requires frozen50percent gate')
    intent._number(profile['controls']['normal_noise_extent_sigma'], 1e-8, .001)
    intent._integer(profile['generator']['subdivisions'], 3, 7)
    intent._integer(profile['roi_grid_size'], 8, 96)
    names = set(); seeds = set()
    for family, spec in profile['generator']['families'].items():
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}', family):
            raise ValueError('Unsafe family label')
        intent._vector(spec['axes'], 3); intent._vector(spec['frequency'], 3)
        for axis in spec['axes']:intent._number(axis, .1, 4.)
        intent._number(spec['warp'], 0, .1); intent._number(spec['phase'], -10, 10)
    for case in profile['cases']:
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', case['name']) or case['name'] in names:
            raise ValueError('Unsafe or duplicate case label')
        if case['split'] not in ('development', 'heldout') or case['family'] not in profile['generator']['families']:
            raise ValueError('Unknown family/split')
        intent._integer(case['seed'], 0, 2**32-1)
        if case['seed'] in seeds:
            raise ValueError('Duplicate seed')
        intent._number(case['scale'], .1, 10.)
        intent._vector(case['euler_degrees'], 3); intent._vector(case['translation'], 3)
        names.add(case['name']); seeds.add(case['seed'])
    if not 2 <= len(names) <= 16 or not any(c['split'] == 'heldout' for c in profile['cases']):
        raise ValueError('Declared development/heldout cases required')
    for negative in profile['invalid_controls']:
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', negative['name']) or negative['name'] in names:
            raise ValueError('Unsafe or duplicate negative label')
        names.add(negative['name'])
    for path, value in profile['engine_sha256'].items():
        if path not in ENGINE_FILES or sha(path) != value:
            raise ValueError('Frozen engine changed: ' + path)
    if set(profile['engine_sha256']) != set(ENGINE_FILES):
        raise ValueError('Incomplete engine identity')


def engine_profile(profile):
    return dict(schema=profile['schema'], version=profile['version'], id=profile['id']+'-solver',
                selection=profile['selection'], solver=profile['solver'])


def truth_geometry(spec, generator):
    mesh = trimesh.creation.icosphere(subdivisions=generator['subdivisions'])
    directions = np.asarray(mesh.vertices).copy()
    fx, fy, fz = spec['frequency']
    radial = 1 + spec['warp']*np.sin(fx*directions[:, 0]+fy*directions[:, 1]+spec['phase'])*np.cos(fz*directions[:, 2])
    protected_features = np.zeros(len(directions), bool)
    for feature in generator['features']:
        center = np.asarray(feature['direction'], dtype=float); center /= np.linalg.norm(center)
        cosine = np.clip(directions @ center, -1, 1)
        radial += feature['amplitude']*np.exp(-(1-cosine)/feature['width']**2)
        protected_features |= cosine >= np.cos(np.radians(feature['protected_angle_degrees']))
    mesh.vertices = directions*radial[:, None]*np.asarray(spec['axes'])
    p = generator['permissions']
    allowed = ((directions[:, 2] > p['minimum_z']) & (np.abs(directions[:, 0]) < p['maximum_abs_x']) &
               (directions[:, 1] > p['minimum_y']) & (directions[:, 1] < p['maximum_y']) & ~protected_features)
    return mesh, allowed, protected_features


def frame_matrix(case):
    frame = trimesh.transformations.euler_matrix(*np.radians(case['euler_degrees']), axes='sxyz')
    frame[:3, :3] *= case['scale']; frame[:3, 3] = case['translation']
    return frame


def transform_mesh(mesh, frame):
    return trimesh.Trimesh(trimesh.transform_points(mesh.vertices, frame), mesh.faces.copy(), process=False)


def input_gate(audits):
    return all(audits[key]['no_detected_defects'] and audits[key]['watertight'] and
               audits[key]['winding_consistent'] and audits[key]['oriented_volume'] for key in ('canonical', 'float32'))


def audit_pair(mesh, output):
    output.mkdir(parents=True, exist_ok=False)
    rounded = trimesh.Trimesh(mesh.vertices.astype(np.float32).astype(float), mesh.faces, process=False)
    return dict(canonical=audit_mesh(mesh, output/'canonical'), float32=audit_mesh(rounded, output/'float32'))


class Resources:
    def __enter__(self):
        self.started = time.monotonic(); self.stop = threading.Event(); self.process = psutil.Process()
        self.data = dict(peak_sampled_tree_rss_bytes=0, minimum_available_ram_bytes=None,
                         available_ram_reserve_bytes=0, telemetry_errors=0)
        def sample():
            while not self.stop.is_set():
                try:
                    rss = sum(p.memory_info().rss for p in [self.process, *self.process.children(recursive=True)] if p.is_running())
                    self.data['peak_sampled_tree_rss_bytes'] = max(self.data['peak_sampled_tree_rss_bytes'], rss)
                    available = psutil.virtual_memory().available
                    old = self.data['minimum_available_ram_bytes']
                    self.data['minimum_available_ram_bytes'] = available if old is None else min(old, available)
                except Exception:
                    self.data['telemetry_errors'] += 1
                self.stop.wait(.1)
        self.thread = threading.Thread(target=sample, daemon=True); self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set(); self.thread.join(2); self.data['seconds'] = time.monotonic()-self.started


def load_npz(path):
    with np.load(path, allow_pickle=False) as data:
        return trimesh.Trimesh(data['vertices'].copy(), data['faces'].copy(), process=False)


def detail_reference(mesh, truth, protected, regions, size):
    """Verify frozen first-hit faces actually belong to explicit protection."""
    result = {}; extent = max(truth.extents); lower, upper = truth.bounds
    for name, (a, b, c, d) in regions.items():
        xx, yy = np.meshgrid(np.linspace(lower[0]+a*truth.extents[0], lower[0]+b*truth.extents[0], size),
                             np.linspace(lower[1]+c*truth.extents[1], lower[1]+d*truth.extents[1], size))
        origins = np.column_stack([xx.ravel(), yy.ravel(), np.full(xx.size, upper[2]+extent)])
        seen = np.zeros(len(origins), bool)
        for start in range(0, len(origins), 64):
            batch = origins[start:start+64]
            _, rays, faces = mesh.ray.intersects_location(batch, np.tile([0, 0, -1], (len(batch), 1)), multiple_hits=False)
            if not protected[mesh.faces[faces]].all():
                raise ValueError('Detail ROI includes unprotected geometry: '+name)
            seen[start+rays] = True
        if not seen.all():
            raise ValueError('Incomplete fixed ROI visibility: '+name)
        result[name] = depth(mesh, truth, (a, b, c, d), size=size)
        retention(result[name], result[name], extent)
    return result


def freeze(output, profile_path=PROFILE):
    profile = json.loads(Path(profile_path).read_text()); validate_profile(profile)
    output.mkdir(parents=True, exist_ok=False); ep = engine_profile(profile)
    write_json(output/'profile.json', profile); write_json(output/'engine-profile.json', ep)
    report = dict(status='constructing', cases=[], negatives=[])
    with Resources() as resources:
        try:
            families = {}
            for name, spec in profile['generator']['families'].items():
                folder = output/('family-'+name); folder.mkdir()
                truth, allowed, features = truth_geometry(spec, profile['generator'])
                binding = intent.source_reference(truth); analysis = analyze(truth)
                allowed[analysis['protected_vertices']] = False
                graph = intent.from_analysis(analysis, truth, binding)
                ann = organic_v3.annotation(truth, np.flatnonzero(allowed).tolist(), np.flatnonzero(~allowed).tolist(),
                                             provenance='Explicit local parametric permissions and raised-detail protection; no inferred semantics')
                layout = organic_v3.plan(truth, graph, binding, ann, ep)
                if len(layout['core']) < ep['selection']['minimum_core']:
                    raise ValueError('Declared family has insufficient fixed core: '+name)
                np.savez(folder/'truth-local.npz', vertices=truth.vertices, faces=truth.faces)
                np.savez(folder/'cohorts.npz', core=layout['core'], collar=layout['collar'],
                         injected=np.sort(np.r_[layout['core'], layout['collar']]))
                np.savez(folder/'permissions.npz', allowed=allowed, protected_features=features)
                families[name] = (truth, allowed, folder, layout)
            for case in profile['cases']:
                truth_local, allowed, family_folder, layout = families[case['family']]
                folder = output/case['name']; folder.mkdir(); frame = frame_matrix(case)
                source_local = truth_local.copy()
                with np.load(family_folder/'cohorts.npz', allow_pickle=False) as data:
                    injected = data['injected']
                noise = np.random.default_rng(case['seed']).normal(0, max(truth_local.extents)*profile['controls']['normal_noise_extent_sigma'], (len(injected), 1))
                source_local.vertices[injected] += noise*truth_local.vertex_normals[injected]
                source = transform_mesh(source_local, frame); truth = transform_mesh(truth_local, frame)
                np.savez(folder/'input.npz', vertices=source.vertices, faces=source.faces)
                np.savez(folder/'truth.npz', vertices=truth.vertices, faces=truth.faces)
                source.export(folder/'input.glb'); truth.export(folder/'truth.glb'); write_json(folder/'frame.json', frame.tolist())
                binding = intent.source_reference(source); graph = intent.from_analysis(analyze(source), source, binding)
                intent.save(folder/'graph/intent.json', graph, source, binding)
                ann = organic_v3.annotation(source, np.flatnonzero(allowed).tolist(), np.flatnonzero(~allowed).tolist(),
                                             provenance='Frozen explicit family permissions; all graph hard constraints remain additional locks',
                                             origin_source_sha256=geometry_hash(truth.vertices, truth.faces))
                write_json(folder/'annotation.json', ann)
                incoming = transform_mesh(load_mesh((folder/'input.glb').read_bytes()), np.linalg.inv(frame))
                protected = ~allowed
                depths = detail_reference(incoming, truth_local, protected, profile['front_depth_rois'], profile['roi_grid_size'])
                np.savez(folder/'detail-depths.npz', **depths)
                center = truth_local.bounds.mean(axis=0); extent = max(truth_local.extents)
                camera = look_at_camera(center+[0, 0, extent*2.5], center, 384, 384)
                write_json(folder/'camera.json', camera.to_dict())
                reference = transform_mesh(load_mesh((folder/'truth.glb').read_bytes()), np.linalg.inv(frame))
                _, face_ids, _ = render_buffers(reference, camera)
                core_mask = np.zeros(len(truth.vertices), bool); core_mask[layout['core']] = True
                body = np.zeros(face_ids.shape, bool); visible = face_ids >= 0
                body[visible] = core_mask[truth.faces[face_ids[visible]]].all(axis=1)
                np.save(folder/'body-mask.npy', body); np.save(folder/'truth-mask.npy', face_ids >= 0)
                truth_audits = audit_pair(truth, folder/'truth-audits'); source_audits = audit_pair(source, folder/'input-audits')
                record = dict(**case, core=len(layout['core']), collar=len(layout['collar']),
                              source_sha256=binding['geometry_sha256'], truth_sha256=geometry_hash(truth.vertices, truth.faces),
                              graph_sha256=digest(graph.graph), annotation_sha256=digest(ann),
                              truth_audits=truth_audits, input_audits=source_audits,
                              input_valid=bool(input_gate(truth_audits) and input_gate(source_audits)))
                write_json(folder/'fixture-case.json', record); report['cases'].append(record)
                print(json.dumps(dict(phase='input-audit', name=case['name'], valid=record['input_valid'], core=record['core'])), flush=True)
            for negative in profile['invalid_controls']:
                original = Path(negative['input_npz']).resolve()
                if not original.is_relative_to((Path.cwd()/'output/verification').resolve()) or sha(original) != negative['sha256']:
                    raise ValueError('Negative control identity/path changed')
                if sha(original.parent/'validation/validation.json') != negative['previous_validation_sha256']:
                    raise ValueError('Historical rejection evidence changed')
                folder = output/negative['name']; folder.mkdir(); shutil.copyfile(original, folder/'input.npz')
                source = load_npz(folder/'input.npz')
                if geometry_hash(source.vertices, source.faces) != negative['source_sha256']:
                    raise ValueError('Negative ordered geometry changed')
                audits = audit_pair(source, folder/'input-audits')
                record = dict(name=negative['name'], source_sha256=negative['source_sha256'], input_audits=audits,
                              input_valid=input_gate(audits), expected='reject-invalid-input', historical=negative)
                write_json(folder/'fixture-negative.json', record); report['negatives'].append(record)
                print(json.dumps(dict(phase='negative-input-audit', name=negative['name'], rejected=not record['input_valid'])), flush=True)
            report.update(status='frozen-before-correction', all_positive_inputs_valid=all(c['input_valid'] for c in report['cases']),
                          all_negative_inputs_rejected=all(not c['input_valid'] for c in report['negatives']),
                          profile_sha256=digest(profile), engine_profile_sha256=digest(ep),
                          code_sha256={__file__.replace(str(Path.cwd())+os.sep, '').replace('\\', '/'): sha(__file__)})
        except BaseException as error:
            report.update(status='failed', error=f'{type(error).__name__}: {error}'); raise
        finally:
            report['resources'] = resources.data
            write_json(output/'freeze-report.json', report)
    write_json(output/'freeze-report.json', report)
    hashes = {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob('*')) if p.suffix in ('.json', '.npz', '.npy', '.glb')}
    write_json(output/'fixture.json', dict(schema='genie.organic-family-fixture', version=1, profile_sha256=digest(profile),
               engine_profile_sha256=digest(ep), code_sha256=report['code_sha256'], sha256=hashes,
               all_positive_inputs_valid=report['all_positive_inputs_valid'], all_negative_inputs_rejected=report['all_negative_inputs_rejected']))
    print(json.dumps(dict(status=report['status'], all_inputs_valid=report['all_positive_inputs_valid'], resources=resources.data)), flush=True)


def load_fixture(folder):
    folder = Path(folder); manifest = json.loads((folder/'fixture.json').read_text())
    if manifest.get('schema') != 'genie.organic-family-fixture' or type(manifest.get('version')) is not int or manifest['version'] != 1:
        raise ValueError('Unsupported frozen fixture')
    verify_assets(folder, manifest['sha256'])
    for name, value in manifest['code_sha256'].items():
        if sha(name) != value:
            raise ValueError('Fixture generator code changed')
    profile = json.loads((folder/'profile.json').read_text()); validate_profile(profile)
    ep = json.loads((folder/'engine-profile.json').read_text())
    if digest(profile) != manifest['profile_sha256'] or ep != engine_profile(profile) or digest(ep) != manifest['engine_profile_sha256']:
        raise ValueError('Frozen profile binding changed')
    return profile, ep, manifest


def hard_locks(graph, annotation):
    locked = set(annotation['protected_vertices']); regions = {r['id']: r for r in graph.graph['regions']}
    for constraint in graph.graph['constraints']:
        if constraint['hard']:
            if constraint['kind'] == 'preserve-source':
                locked.update(json.loads(graph.artifacts[regions[constraint['target']]['support']])['vertices'])
            else:
                locked.add(constraint['vertex'])
    for decision in graph.graph['decisions']:
        if decision['choice'] == 'reject':
            locked.update(json.loads(graph.artifacts[regions[decision['region']]['support']])['vertices'])
    return np.array(sorted(locked), dtype=int)


def evaluate_case(fixture, output, case, profile, ep):
    folder = fixture/case['name']; result = output/case['name']; result.mkdir()
    frozen = json.loads((folder/'fixture-case.json').read_text())
    # Gate source validity using the actual bound canonical/Float32 audit data,
    # rather than trusting an editable convenience boolean in the manifest.
    valid = input_gate(frozen['input_audits']) and input_gate(frozen['truth_audits'])
    if not valid:
        record = dict(name=case['name'], split=case['split'], choice='invalid-positive-input', qualified=False, proposal_invoked=False)
        write_json(result/'report.json', record); return record
    source = load_npz(folder/'input.npz'); source_hash = geometry_hash(source.vertices, source.faces)
    truth = load_npz(folder/'truth.npz'); binding = intent.source_reference(source)
    graph = intent.load(folder/'graph/intent.json', source, binding); graph_hash = digest(graph.graph)
    ann = json.loads((folder/'annotation.json').read_text()); organic_v3.validate_annotation(ann, source)
    candidate = organic_v3.propose(source, graph, binding, ann, ep)
    write_json(result/'candidate-receipt.json', candidate.receipt)
    validation = organic_v3.qualify(source, graph, binding, ann, ep, candidate, result/'validation')
    np.savez(result/'candidate.npz', vertices=candidate.mesh.vertices, faces=candidate.mesh.faces)
    candidate.mesh.export(result/'candidate.glb'); exported = load_mesh((result/'candidate.glb').read_bytes())
    source32 = load_mesh((folder/'input.glb').read_bytes()); locked = hard_locks(graph, ann)
    outside = np.setdiff1d(np.arange(len(source.vertices)), candidate.receipt['moved_vertices'])
    exact = bool(np.array_equal(exported.faces, source.faces) and np.array_equal(candidate.mesh.vertices[locked], source.vertices[locked]) and
                 np.array_equal(exported.vertices[locked], source32.vertices[locked]) and np.array_equal(exported.vertices[outside], source32.vertices[outside]))
    with np.load(fixture/('family-'+case['family'])/'cohorts.npz', allow_pickle=False) as data:
        core = data['core']; collar = data['collar']
    errors = {}
    for name, ids in [('core', core), ('collar', collar)]:
        before = region_error(source, truth, ids); after = region_error(exported, truth, ids)
        errors[name] = dict(before=before, after=after, reduction=1-after['rms']/before['rms'])
    floor = float(np.linalg.norm(source.vertices-source32.vertices, axis=1).max())
    quality = bool(errors['core']['reduction'] >= profile['controls']['minimum_frozen_core_truth_rms_reduction'] and
                   errors['collar']['after']['rms'] <= errors['collar']['before']['rms']+floor)
    inverse = np.linalg.inv(np.asarray(json.loads((folder/'frame.json').read_text())))
    local_candidate = transform_mesh(exported, inverse); local_input = transform_mesh(source32, inverse)
    local_truth = load_npz(fixture/('family-'+case['family'])/'truth-local.npz'); detail = {}
    with np.load(folder/'detail-depths.npz', allow_pickle=False) as depths:
        for name, roi in profile['front_depth_rois'].items():
            current = depth(local_candidate, local_truth, roi, size=profile['roi_grid_size'])
            detail[name] = retention(depths[name], current, max(local_truth.extents))
            detail[name]['exact_depth_equal'] = bool(np.array_equal(depths[name], current))
    camera = MaterialCamera.from_dict(json.loads((folder/'camera.json').read_text()))
    target = np.load(folder/'truth-mask.npy', allow_pickle=False); body = np.load(folder/'body-mask.npy', allow_pickle=False)
    outlines = dict(input=silhouette(local_input, camera, target, body), candidate=silhouette(local_candidate, camera, target, body))
    reference = all(outlines['candidate'][name]['iou'] >= outlines['input'][name]['iou'] for name in ('whole', 'body'))
    qualified = bool(validation['structurally_qualified'] and exact and quality and reference and all(v['exact_depth_equal'] for v in detail.values()))
    choice = 'correct-control' if qualified else 'reject-control'
    if geometry_hash(source.vertices, source.faces) != source_hash or digest(graph.graph) != graph_hash:
        raise RuntimeError('Source/GIG mutated')
    record = dict(name=case['name'], split=case['split'], family=case['family'], seed=case['seed'], choice=choice, qualified=qualified,
                  proposal_invoked=True, source_sha256=source_hash, truth_sha256=frozen['truth_sha256'], graph_sha256=graph_hash,
                  annotation_sha256=digest(ann), engine_profile_sha256=digest(ep), profile_sha256=digest(profile),
                  core=len(core), collar=len(collar), exact_protected_exterior_connectivity=exact, body_errors=errors,
                  source_float32_roundtrip_floor=floor, detail_retention=detail, synthetic_reference=outlines,
                  reference_nonregression=reference, independent_truth_pass=quality, proposal=candidate.receipt, validation=validation,
                  source_and_graph_unchanged=True, production_approved=False, real_panda_quality_approved=False)
    decision = dict(schema='genie.organic-family-decision', version=1, experimental_only=True, choice=choice,
                    source_sha256=source_hash, graph_sha256=graph_hash, annotation_sha256=digest(ann), profile_sha256=digest(profile),
                    engine_profile_sha256=digest(ep), candidate_sha256=candidate.receipt['candidate_sha256'],
                    candidate_npz_sha256=sha(result/'candidate.npz'), output_sha256=sha(result/'candidate.glb'), validation_sha256=digest(validation),
                    production_approved=False)
    write_json(result/'decision.json', decision); write_json(result/'report.json', record)
    print(json.dumps(dict(name=case['name'], choice=choice, core_recovery=errors['core']['reduction'], collar_recovery=errors['collar']['reduction'], structural=validation['structurally_qualified'], detail_exact=all(v['exact_depth_equal'] for v in detail.values()))), flush=True)
    return record


def run(fixture, output):
    profile, ep, manifest = load_fixture(fixture); output.mkdir(parents=True, exist_ok=False)
    report = dict(status='running', fixture_sha256=sha(fixture/'fixture.json'), profile_sha256=digest(profile),
                  engine_profile_sha256=digest(ep), cases=[], negatives=[], production_approved=False)
    with Resources() as resources:
        try:
            for case in profile['cases']:
                report['cases'].append(evaluate_case(fixture, output, case, profile, ep))
            for negative in profile['invalid_controls']:
                folder = fixture/negative['name']; frozen = json.loads((folder/'fixture-negative.json').read_text())
                rejected = not input_gate(frozen['input_audits'])
                record = dict(name=negative['name'], choice='reject-invalid-input' if rejected else 'unexpected-valid-input',
                              expected_rejection_passed=rejected, proposal_invoked=False, source_sha256=frozen['source_sha256'], input_audits=frozen['input_audits'])
                report['negatives'].append(record)
            report.update(status='completed-organic-family-experiment', qualified_controls=sum(c['qualified'] for c in report['cases']),
                          heldout_qualified=sum(c['qualified'] for c in report['cases'] if c['split'] == 'heldout'),
                          family_qualified=bool(all(c['qualified'] for c in report['cases']) and all(n['expected_rejection_passed'] for n in report['negatives'])),
                          code_sha256={name: sha(name) for name in (*ENGINE_FILES, 'scripts/diagnostics/surface_v3_organic_family_verify.py')})
        except BaseException as error:
            report.update(status='failed', error=f'{type(error).__name__}: {error}'); raise
        finally:
            report['resources'] = resources.data; write_json(output/'report.json', report)
    write_json(output/'report.json', report)
    print(json.dumps(dict(status=report['status'], qualified=report['qualified_controls'], heldout=report['heldout_qualified'], family_qualified=report['family_qualified'], resources=resources.data)), flush=True)


def review(fixture, run_folder, output):
    profile, _, _ = load_fixture(fixture); report = json.loads((run_folder/'report.json').read_text())
    if report['status'] != 'completed-organic-family-experiment' or report['fixture_sha256'] != sha(fixture/'fixture.json'):
        raise ValueError('Completed matching frozen run required')
    output.mkdir(parents=True, exist_ok=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    summary = dict(run_sha256=sha(run_folder/'report.json'), review_code_sha256=sha(__file__), cases=[])
    for case in report['cases']:
        if not case['proposal_invoked']:continue
        folder = fixture/case['name']; inverse = np.linalg.inv(np.asarray(json.loads((folder/'frame.json').read_text())))
        truth = transform_mesh(load_npz(folder/'truth.npz'), inverse)
        incoming = transform_mesh(load_mesh((folder/'input.glb').read_bytes()), inverse)
        candidate = transform_mesh(load_mesh((run_folder/case['name']/'candidate.glb').read_bytes()), inverse)
        camera = MaterialCamera.from_dict(json.loads((folder/'camera.json').read_text()))
        fig, axes = plt.subplots(1, 3, figsize=(12, 4))
        for axis, mesh, label in zip(axes, [truth, incoming, candidate], ['Analytic truth', 'Frozen noisy input', 'Unchanged solver candidate']):
            axis.imshow(render_preview(mesh, camera)); axis.set_title(label); axis.axis('off')
        fig.suptitle(case['name']+' / '+case['choice']+' / known-source control only'); fig.tight_layout()
        fig.savefig(output/(case['name']+'.png'), dpi=140); plt.close(fig)
        summary['cases'].append(dict(name=case['name'], choice=case['choice'], candidate_sha256=sha(run_folder/case['name']/'candidate.glb')))
    fig, axis = plt.subplots(figsize=(10, 4))
    values = [100*c.get('body_errors', {}).get('core', {}).get('reduction', 0) for c in report['cases']]
    axis.bar([c['name'] for c in report['cases']], values, color=['#367d68' if c['qualified'] else '#b65b48' for c in report['cases']])
    axis.axhline(50, color='black', linestyle='--', label='Frozen50% core RMS gate')
    axis.set(ylabel='Core truth RMS recovery (%)', title='Same frozen core IDs; hard pins/abstentions remain in scores')
    axis.tick_params(axis='x', rotation=25); axis.legend(); fig.tight_layout(); fig.savefig(output/'recovery-summary.png', dpi=145); plt.close(fig)
    first = next(c for c in report['cases'] if c['proposal_invoked']); folder = fixture/first['name']
    with np.load(fixture/('family-'+first['family'])/'cohorts.npz', allow_pickle=False) as data:ids = data['core']
    source = load_npz(folder/'input.npz'); truth = load_npz(folder/'truth.npz')
    candidate = load_mesh((run_folder/first['name']/'candidate.glb').read_bytes())
    before = np.linalg.norm(source.vertices[ids]-truth.vertices[ids], axis=1); after = np.linalg.norm(candidate.vertices[ids]-truth.vertices[ids], axis=1)
    bins = np.linspace(0, max(before.max(), after.max()), 50)
    fig, axis = plt.subplots(figsize=(8, 4)); axis.hist(before, bins=bins, alpha=.6, label='Noisy input'); axis.hist(after, bins=bins, alpha=.6, label='Candidate')
    axis.set(xlabel='Error to frozen analytic truth (world model units)', ylabel='Frozen core vertex count', title=first['name']); axis.legend()
    fig.tight_layout(); fig.savefig(output/'core-errors.png', dpi=145); plt.close(fig)
    write_json(output/'review.json', summary); print(json.dumps(dict(cases=len(summary['cases']), output=str(output))))


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('action', choices=['freeze', 'run', 'review'])
    parser.add_argument('--profile', type=Path, default=PROFILE); parser.add_argument('--fixture', type=Path)
    parser.add_argument('--run', type=Path); parser.add_argument('--output', type=Path, required=True); args = parser.parse_args()
    if args.action == 'freeze':freeze(args.output.resolve(), args.profile)
    elif args.action == 'run':
        if args.fixture is None:parser.error('--fixture required')
        run(args.fixture.resolve(), args.output.resolve())
    else:
        if args.fixture is None or args.run is None:parser.error('--fixture and --run required')
        review(args.fixture.resolve(), args.run.resolve(), args.output.resolve())


if __name__ == '__main__':main()
