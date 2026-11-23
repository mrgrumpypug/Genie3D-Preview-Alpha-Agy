"""Frozen Stage5 representation regressions; no inference or product changes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from genie3d_api.surfaces import intent, organic_v3, representation_v3 as rep, subdivision
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.autocorrect import digest, separation_guard, _vertex_fans
from genie3d_api.surfaces.document import load_mesh
from scripts.diagnostics import surface_v3_organic_family_verify as family
from scripts.diagnostics.surface_v3_organic_verify import region_error, silhouette
from scripts.diagnostics.surface_v2_relief_verify import depth
from genie3d_api.materials.observations import MaterialCamera

PROFILE = ROOT/'docs/agent/SURFACE_V3_STAGE5_PROFILE.json'
CODE = ['genie3d_api/surfaces/representation_v3.py', 'scripts/diagnostics/surface_v3_representation_verify.py',
        'genie3d_api/surfaces/subdivision.py', 'genie3d-app/src/features/surfaces/subdivision/evaluate.ts']


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def freeze(fixture, targets, output):
    pp, ep, manifest = family.load_fixture(fixture)
    profile = read(PROFILE); rep.validate_profile(profile)
    bound = {}
    for case in pp['cases']:
        name = case['name']; folder = targets/name
        report = read(folder/'report.json'); receipt = read(folder/'candidate-receipt.json')
        target = family.load_npz(folder/'candidate.npz')
        if not report['qualified'] or report['proposal']['candidate_sha256'] != geometry_hash(target.vertices, target.faces) or receipt['candidate_sha256'] != report['proposal']['candidate_sha256']:
            raise ValueError('Prior target qualification/hash mismatch')
        bound[name] = {f: sha(folder/f) for f in ('report.json', 'candidate-receipt.json', 'candidate.npz')}
    output.mkdir(parents=True, exist_ok=False)
    value = dict(schema='genie.stage5-protocol', version=1, fixture=str(fixture.resolve()), targets=str(targets.resolve()),
                 fixture_sha256=sha(fixture/'fixture.json'), profile=profile, cases=pp['cases'], target_sha256=bound,
                 code_sha256={f: sha(ROOT/f) for f in CODE}, gates='profilev1; no tuning after measured regression run; existing Stage4c cases are not fresh held-outs')
    write(output/'protocol.json', value)
    print(json.dumps(dict(protocol_sha256=sha(output/'protocol.json'), cases=len(bound))), flush=True)


def load_protocol(path):
    p = read(path)
    if p.get('schema') != 'genie.stage5-protocol' or p.get('version') != 1:
        raise ValueError('Unsupported Stage5 protocol')
    rep.validate_profile(p['profile'])
    for f, h in p['code_sha256'].items():
        if sha(ROOT/f) != h:
            raise ValueError('Stage5 code changed after freeze: '+f)
    fixture, targets = Path(p['fixture']), Path(p['targets'])
    family.load_fixture(fixture)
    if sha(fixture/'fixture.json') != p['fixture_sha256']:
        raise ValueError('Stage5 fixture identity changed')
    for name, assets in p['target_sha256'].items():
        for f, h in assets.items():
            if sha(targets/name/f) != h:
                raise ValueError('Stage5 target changed')
    return p, fixture, targets


def sampled_error(source, candidate, truth, target, profile):
    active_faces = np.flatnonzero(np.any(np.any(source.triangles != candidate.triangles, axis=2), axis=1))
    if not len(active_faces):
        raise ValueError('No fitted assembly change')
    result = {}
    for count in profile['sampling_counts']:
        rng = np.random.default_rng(profile['sampling_seed']+count)
        # Independent area-weighted triangle samples, never used by the fitter.
        probability = source.area_faces[active_faces]; probability /= probability.sum()
        ids = rng.choice(active_faces, count, p=probability)
        uv = rng.random((count, 2)); uv[uv.sum(axis=1) > 1] = 1-uv[uv.sum(axis=1) > 1]
        bary = np.column_stack([1-uv.sum(axis=1), uv])
        def points(m):
            return np.einsum('ij,ijk->ik', bary, m.triangles[ids])
        def measure(delta):
            d = np.linalg.norm(delta, axis=1)
            return dict(rms=float(np.sqrt(np.mean(d*d))), maximum=float(d.max()))
        before = measure(points(source)-points(truth)); after = measure(points(candidate)-points(truth))
        result[str(count)] = dict(source_truth=before, candidate_truth=after, truth_reduction=1-after['rms']/before['rms'],
                                  candidate_target=measure(points(candidate)-points(target)), scope='matched barycentric samples on actually changed assembly triangles; finite samples')
    return result


def evaluator_agreement(doc, root):
    """Execute actual existing TypeScript evaluator in Node, not a reimplementation.

    Numerical evaluator qualification only; no browser/editor integration claim.
    Native worker is independently rerun on the fitted cage at two grid scales.
    """
    reports = {}
    for resolution in (4, 7):
        folder = root/f'evaluator-{resolution}'; folder.mkdir()
        basis = subdivision.build_basis(doc, resolution=resolution, work_dir=folder/'native')
        python = subdivision.evaluate(doc, basis)['positions']
        layout = subdivision.grid_layout(doc, resolution)
        payload = dict(document=doc, basis={k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in basis.items()},
                       layout={k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in layout.items()})
        write(folder/'input.json', payload)
        script = """import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const {evaluateSubdivision} = await import(pathToFileURL(process.argv[2]).href);
const p = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const r = evaluateSubdivision(p.document, p.basis, p.layout);
fs.writeFileSync(process.argv[4], JSON.stringify({positions:Array.from(r.positions),precise:Array.from(r.precisePositions)}));
"""
        (folder/'evaluate.mjs').write_text(script, encoding='utf-8')
        subprocess.run(['node', str(folder/'evaluate.mjs'), str(ROOT/CODE[3]), str(folder/'input.json'), str(folder/'output.json')], check=True, capture_output=True, timeout=60,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        browser = read(folder/'output.json'); precise = np.array(browser['precise']).reshape(-1, 3)
        normal = subdivision.evaluate(doc, basis)['normals']
        extent = max(float(np.ptp(np.asarray(doc['points']), axis=0).max()), 1e-12)
        native_error = float(np.abs(python-basis['native_positions']).max())
        js_error = float(np.abs(python-precise).max())
        float32_error = float(np.abs(python-np.array(browser['positions']).reshape(-1, 3)).max())
        passed = bool(native_error < extent*1e-10 and js_error < extent*1e-10 and float32_error < extent*2e-7 and np.isfinite(normal).all() and (np.linalg.norm(normal, axis=1) > .99).all())
        reports[str(resolution)] = dict(passed=passed, native_max=native_error, javascript_max=js_error, float32_max=float32_error,
                                       samples=len(python), native_binary_sha256=basis['binary_sha256'], scope='existing TypeScript evaluator in Node; no browser UI qualification')
    return reports


def assembly(source, candidate, root):
    audits = {}
    for name, mesh in (('source', source), ('candidate', candidate)):
        audits[name] = family.audit_pair(mesh, root/name)
    source32 = trimesh.Trimesh(np.asarray(source.vertices, np.float32).astype(float), source.faces, process=False)
    target32 = trimesh.Trimesh(np.asarray(candidate.vertices, np.float32).astype(float), candidate.faces, process=False)
    path = organic_v3.orientation_path(source, candidate); path32 = organic_v3.orientation_path(source32, target32)
    separation = separation_guard(source, candidate, swept_axes=True)
    topology = bool(all(m.is_volume and m.euler_number == source.euler_number and m.body_count == source.body_count and _vertex_fans(m)
                        for m in (source, source32, candidate, target32)) and np.array_equal(source.faces, candidate.faces))
    return dict(passed=bool(all(family.input_gate(a) for a in audits.values()) and topology and path['passed'] and path32['passed'] and separation['passed']),
                audits=audits, topology=topology, orientation=path, orientation_float32=path32, separation=separation)


def run_case(protocol, fixture, targets, output, case):
    name = case['name']; folder = fixture/name; root = output/name; root.mkdir()
    source = family.load_npz(folder/'input.npz'); truth = family.load_npz(folder/'truth.npz')
    target = family.load_npz(targets/name/'candidate.npz'); binding = intent.source_reference(source)
    graph = intent.load(folder/'graph/intent.json', source, binding)
    ann = read(folder/'annotation.json'); pp = read(fixture/'engine-profile.json'); profile = protocol['profile']
    start_source = geometry_hash(source.vertices, source.faces); start_graph = digest(graph.graph)
    record = dict(name=name, stage4c_split=case['split'], stage5_split='frozen-regression', qualified=False, choice='preserve-source', source_sha256=start_source)
    try:
        value, candidate, report = rep.fit(source, graph, binding, ann, pp, target, read(folder/'frame.json'), profile, root/'fit')
        rep.save(root/'representation.json', value, source, graph, binding)
        loaded = rep.load(root/'representation.json', source, graph, binding)
        restored, _ = rep.restore(loaded, source, graph, binding, root/'restored-basis')
        candidate.export(root/'candidate.glb')
        np.savez(root/'candidate.npz', vertices=candidate.vertices, faces=candidate.faces)
        exported = load_mesh((root/'candidate.glb').read_bytes()); source32 = load_mesh((folder/'input.glb').read_bytes())
        layout, ids = rep._permissions(source, graph, binding, ann, pp, lambda: None); locked = layout['weights'] == 0
        exact = bool(np.array_equal(restored.vertices, candidate.vertices) and np.array_equal(candidate.vertices[locked], source.vertices[locked]) and
                     np.array_equal(exported.vertices[locked], source32.vertices[locked]) and np.array_equal(exported.faces, source.faces))
        structural = assembly(source, candidate, root/'assembly')
        evaluator = evaluator_agreement(value['surface'], root)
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
    protocol, fixture, targets = load_protocol(protocol_path)
    output.mkdir(parents=True, exist_ok=False)
    write(output/'protocol.json', protocol)
    with family.Resources() as resources:
        reports = [run_case(protocol, fixture, targets, output, c) for c in protocol['cases']]
    summary = dict(schema='genie.stage5-qualification', version=1, protocol_sha256=sha(protocol_path),
                   qualified=sum(r['qualified'] for r in reports), total=len(reports), cases=reports, resources=resources.data,
                   product_approved=False, scope='existing six Stage4c controls; no fresh held-outs, real-panda or automatic chart/general-intent qualification')
    write(output/'report.json', summary)
    print(json.dumps({k: summary[k] for k in ('qualified', 'total', 'resources')}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); sub = parser.add_subparsers(dest='mode', required=True)
    f = sub.add_parser('freeze'); f.add_argument('--fixture', type=Path, required=True); f.add_argument('--targets', type=Path, required=True); f.add_argument('--output', type=Path, required=True)
    r = sub.add_parser('run'); r.add_argument('--protocol', type=Path, required=True); r.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.mode == 'freeze':
        freeze(args.fixture, args.targets, args.output)
    else:
        run(args.protocol, args.output)
