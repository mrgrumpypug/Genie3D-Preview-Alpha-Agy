"""Stage5k-R sliver-safe baseline (a) and reference-guided artist redraw (b) verification.

Freezes the Stage5k baseline + real-object fixtures, then evaluates both Stage5k-R
candidates (and the bound Stage5k baseline) with the unchanged Stage5k gates,
SliverSafeEditSession bounded edits, controls and a 7-field outcome classification.

Enforces docs/agent/RAM_POLICY.md (host_ram_reserve_bytes == 0; passive RSS/RAM
telemetry only; actual allocation failures propagate). Never modifies original.glb;
every delivered.glb is a raw byte copy of the matching original (unapproved real
deliveries stay byte-exact; product_approved is always false here).
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import time

for _env_key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[_env_key] = '1'

import numpy as np
from PIL import Image
import trimesh

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from genie3d_api.materials.observations import MaterialCamera, render_buffers
from genie3d_api.surfaces import (
    guided_redraw_v3 as gr,
    intent,
    organic_v3,
    path_clearance_v3 as path,
    reference_confidence_v3 as rc,
    synchronized_edit_v3 as sync,
)
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.autocorrect import digest
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.validity_v2 import audit_mesh
from scripts.diagnostics import (
    surface_v3_organic_family_verify as family,
    surface_v3_real_quality_verify as rq,
)

read, sha = rq.read, rq.sha

PROFILE_PATH = ROOT / 'docs/agent/SURFACE_V3_STAGE5KR_PROFILE.json'
DECLARATION_CHECKPOINT_PATH = ROOT / 'output/verification/surface-v3-stage5kr-20261116-checkpoint/declaration-checkpoint.json'
STARTING_STATE_PATH = ROOT / 'output/verification/surface-v3-stage5kr-20261116-checkpoint/starting-state.json'
S5K_FIXTURE = ROOT / 'output/verification/surface-v3-stage5k-fixture-20261113-a'
S5K_FINAL = ROOT / 'output/verification/surface-v3-stage5k-final-20261113-a'
DEFAULT_FIXTURE = ROOT / 'output/verification/surface-v3-stage5kr-fixture-20261116-a'
DEFAULT_OUTPUT = ROOT / 'output/verification/surface-v3-stage5kr-final-20261116-a'

CASES = (('panda-body', 'panda'), ('car-hood', 'car'))
METRICS = (
    'normal_residual_rms',
    'normal_residual_source_normal_rms',
    'quadratic_plane_fit_residual_rms',
    'uniform_laplacian_roughness',
    'cotangent_laplacian_roughness',
)
COHORTS = ('core', 'collar', 'eligible')
CASE_FILES = (
    'original.glb', 'input.png', 'camera.json', 'binding.json', 'annotation.json',
    'engine-profile.json', 'rest.json', 'cohorts.npz', 'reference-buffers.npz',
    'component-maps.npz', 'inventory.json', 'operations.json', 'frame.json',
    'cameras.json', 'planning.json',
)
PANDA_ONLY_FILES = ('prior-protected-depths.npz', 'prior-profile.json')
CODE_FILES = sorted(set(rq.CODE_FILES + [
    'genie3d_api/surfaces/guided_redraw_v3.py',
    'genie3d_api/surfaces/reference_confidence_v3.py',
    'scripts/diagnostics/surface_v3_stage5kr_verify.py',
]))


# ---------------------------------------------------------------- utilities
def _plain(o):
    if isinstance(o, dict):
        return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, np.ndarray):
        return _plain(o.tolist())
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, Path):
        return str(o)
    if isinstance(o, (set, frozenset)):
        return sorted(_plain(v) for v in o)
    return o


def jwrite(destination: Path, value: object) -> None:
    rq.atomic_write_json(Path(destination), _plain(value))


class Checks:
    """Flat list of named pass/fail gates; the final report requires 0 failures."""

    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, name: str, ok: bool, detail: object = None) -> bool:
        row = {'name': name, 'passed': bool(ok)}
        if detail is not None:
            row['detail'] = _plain(detail)
        self.rows.append(row)
        if not ok:
            print(json.dumps({'CHECK_FAILED': name, 'detail': row.get('detail')}), flush=True)
        return bool(ok)

    @property
    def failed(self) -> list[dict]:
        return [r for r in self.rows if not r['passed']]


def mesh32(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    return trimesh.Trimesh(np.asarray(mesh.vertices).astype(np.float32).astype(np.float64), mesh.faces, process=False)


def validate_kr_profile(profile: dict) -> None:
    if profile.get('schema') != 'genie3d.surface.stage5kr.profile.v1' or profile.get('version') != 1:
        raise ValueError('Unsupported Stage5k-R profile schema/version')
    if profile.get('host_ram_reserve_bytes') != 0:
        raise ValueError('Stage5k-R requires host_ram_reserve_bytes == 0')
    ram = profile.get('ram_policy', {})
    if (
        ram.get('host_ram_reserve_bytes') != 0
        or ram.get('allow_arbitrary_ram_guard') is not False
        or ram.get('allow_percent_ram_cutoff') is not False
        or ram.get('allow_commit_charge_refusal') is not False
    ):
        raise ValueError('Stage5k-R RAM policy violation')
    if not profile.get('cohorts', {}).get('full_cohort_denominator_enforced', False):
        raise ValueError('Stage5k-R requires full_cohort_denominator_enforced == true')


def _require_sha(p: Path, expected: str, label: str) -> str:
    return rq._require_sha(p, expected, label)


def _code_snapshot() -> dict[str, str]:
    return {rel: sha(ROOT / rel) for rel in CODE_FILES}


# ------------------------------------------------------------------- freeze
def freeze(output: Path) -> None:
    profile = read(PROFILE_PATH)
    validate_kr_profile(profile)
    checkpoint = read(DECLARATION_CHECKPOINT_PATH)
    if checkpoint.get('host_ram_reserve_bytes') != 0:
        raise ValueError('Declaration checkpoint violates host_ram_reserve_bytes == 0')
    for rel, spec in checkpoint['owned_declaration_files'].items():
        _require_sha(ROOT / rel, spec['sha256'], f'declaration:{rel}')
    native_cfg = profile['bindings']['native_binary']
    native_sha = _require_sha(ROOT / native_cfg['path'], native_cfg['sha256'], 'genie-subdivision.exe')
    prior_profiles = {k: _require_sha(ROOT / v['path'], v['sha256'], f'prior_profile.{k}')
                      for k, v in profile['bindings']['prior_profiles'].items()}
    prior_evidence = {k: _require_sha(ROOT / v['path'], v['sha256'], f'prior_evidence.{k}')
                      for k, v in profile['bindings']['prior_evidence'].items()}

    s5k_manifest = read(S5K_FIXTURE / 'fixture.json')
    s5k_assets = s5k_manifest['assets_sha256']
    s5k_report_path = S5K_FINAL / 'report.json'
    s5k_report_sha = _require_sha(s5k_report_path, profile['bindings']['prior_evidence']['stage5k_report']['sha256'], 'stage5k_report')
    s5k_report = read(s5k_report_path)

    def copy_bound(rel: str, dst: Path) -> str:
        src = S5K_FIXTURE / rel
        if rel not in s5k_assets:
            raise ValueError(f'Stage5k fixture does not bind asset {rel}')
        actual = _require_sha(src, s5k_assets[rel], f'stage5k_fixture:{rel}')
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        return actual

    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(PROFILE_PATH, output / 'profile.json')
    shutil.copyfile(DECLARATION_CHECKPOINT_PATH, output / 'declaration-checkpoint.json')
    shutil.copyfile(STARTING_STATE_PATH, output / 'starting-state.json')
    for name in ('edit-profile.json', 'clearance-profile.json'):
        copy_bound(name, output / name)
    shutil.copyfile(s5k_report_path, output / 'stage5k-final-report.json')

    cases_info: dict[str, dict] = {}
    for case_name, obj_name in CASES:
        ob = profile['bindings']['real_objects'][obj_name]
        expected_counts = profile['cohorts']['primary'][case_name]['counts']
        cdir = output / case_name
        files = list(CASE_FILES) + (list(PANDA_ONLY_FILES) if obj_name == 'panda' else [])
        for f in files:
            copy_bound(f'{case_name}/{f}', cdir / f)
        for rel in sorted(k for k in s5k_assets if k.startswith(f'{case_name}/graph/')):
            copy_bound(rel, output / rel)
        _require_sha(cdir / 'original.glb', ob['original_glb']['sha256'], f'{case_name}.original')
        _require_sha(cdir / 'input.png', ob['input_png']['sha256'], f'{case_name}.input_png')
        _require_sha(cdir / 'camera.json', ob['camera_json']['sha256'], f'{case_name}.camera_json')

        source = load_mesh((cdir / 'original.glb').read_bytes())
        if geometry_hash(source.vertices, source.faces) != ob['geometry_sha256']:
            raise ValueError(f'{case_name} geometry_sha256 mismatch')
        if int(source.body_count) != ob['components'] or int(source.euler_number) != ob['euler']:
            raise ValueError(f'{case_name} topology mismatch')
        with np.load(cdir / 'cohorts.npz', allow_pickle=False) as cz:
            counts = {
                'core_vertices': int(len(cz['core'])), 'collar_vertices': int(len(cz['collar'])),
                'eligible_vertices': int(len(cz['eligible'])), 'zero_weight_locked_vertices': int(len(cz['locked'])),
                'contact_frozen_vertices': int(len(cz['contact_frozen'])),
                'atlas_uncovered_vertices': int(len(cz['atlas_uncovered'])),
            }
        for k, v in counts.items():
            if v != expected_counts[k]:
                raise ValueError(f'{case_name} cohort count mismatch {k}: {v} != {expected_counts[k]}')

        # Bound Stage5k baseline (rest_parent) -- no re-fit.
        s5k_rest = S5K_FINAL / case_name / 'rest_parent'
        bdir = cdir / 'baseline-stage5k'
        bdir.mkdir(parents=True)
        bsha = {}
        for f in ('candidate.npz', 'candidate.glb', 'delivered.glb', 'atlas.json'):
            shutil.copyfile(s5k_rest / f, bdir / f)
            bsha[f] = sha(bdir / f)
        if bsha['delivered.glb'] != ob['original_glb']['sha256']:
            raise ValueError(f'Stage5k delivered.glb for {case_name} is not byte-exact to original.glb')
        if bsha['candidate.npz'] != s5k_assets[f'{case_name}/stage5h-candidate.npz'] or bsha['candidate.glb'] != s5k_assets[f'{case_name}/stage5h-candidate.glb']:
            raise ValueError(f'Stage5k rest_parent candidate differs from frozen Stage5h candidate for {case_name}')
        atlas = read(bdir / 'atlas.json')
        if atlas['rest'] != read(cdir / 'rest.json'):
            raise ValueError(f'{case_name} bound atlas rest differs from frozen rest.json')
        base_mesh = family.load_npz(bdir / 'candidate.npz')
        if geometry_hash(base_mesh.vertices, base_mesh.faces) != atlas['result_sha256']:
            raise ValueError(f'{case_name} bound candidate.npz does not match atlas result_sha256')
        bound_case = s5k_report['primary_cases'][case_name]
        jwrite(bdir / 'report-case.json', {
            'case': case_name,
            'primary_case': bound_case,
            'per_case_outcome_classification': s5k_report['per_case_outcome_classification'][case_name],
        })
        cases_info[case_name] = {
            'object': obj_name,
            'counts': counts,
            'baseline_stage5k': {
                'report_sha256': s5k_report_sha,
                'rest_parent_files_sha256': bsha,
                'candidate_geometry_sha256': atlas['result_sha256'],
                'bound_declared_real_quality_criteria': s5k_report['per_case_outcome_classification'][case_name]['declared_real_quality_criteria'],
                'bound_dihedral_core_max': bound_case['rest_parent']['dihedral_stability']['core']['max'],
                'bound_cotangent_core_before': bound_case['rest_parent']['coherence_before']['core']['cotangent_laplacian_roughness'],
                'bound_cotangent_core_after': bound_case['rest_parent']['coherence_after_float32']['core']['cotangent_laplacian_roughness'],
            },
        }

    invalid_info = []
    for ctrl in profile['controls']['retained_invalid_source_controls']:
        seed = int(ctrl['seed'])
        cdir = output / 'controls' / f'invalid-{seed}'
        cdir.mkdir(parents=True)
        for key, name in (('input_glb', 'input.glb'), ('input_npz', 'input.npz'), ('report', 'report.json')):
            _require_sha(ROOT / ctrl[key], ctrl[f'{key}_sha256'], f'control-{seed}.{name}')
            shutil.copyfile(ROOT / ctrl[key], cdir / name)
        rep = read(cdir / 'report.json')
        if rep.get('source_sha256') != ctrl['source_geometry_sha256'] or rep.get('choice') != ctrl['expected_choice']:
            raise ValueError(f'Retained invalid control {seed} metadata mismatch')
        invalid_info.append({'seed': seed, 'source_geometry_sha256': ctrl['source_geometry_sha256']})

    assets_sha = {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob('*')) if p.is_file()}
    manifest = {
        'schema': 'genie.stage5kr.real-redraw-fixture',
        'version': 1,
        'host_ram_reserve_bytes': 0,
        'profile_sha256': sha(PROFILE_PATH),
        'declaration_checkpoint_sha256': sha(DECLARATION_CHECKPOINT_PATH),
        'declaration_commit': checkpoint['commit'],
        'native_sha256': native_sha,
        'prior_profiles_sha256': prior_profiles,
        'prior_evidence_sha256': prior_evidence,
        'stage5k_fixture_sha256': sha(S5K_FIXTURE / 'fixture.json'),
        'stage5k_report_sha256': s5k_report_sha,
        'cases': cases_info,
        'retained_invalid_controls': invalid_info,
        'code_sha256': _code_snapshot(),
        'assets_sha256': assets_sha,
    }
    jwrite(output / 'fixture.json', manifest)
    print(json.dumps({'status': 'frozen', 'fixture_sha256': sha(output / 'fixture.json'), 'assets': len(assets_sha)}), flush=True)


def load_fixture(folder: Path) -> dict:
    manifest = read(folder / 'fixture.json')
    if manifest.get('schema') != 'genie.stage5kr.real-redraw-fixture' or manifest.get('version') != 1:
        raise ValueError('Unsupported Stage5k-R fixture schema/version')
    if manifest.get('host_ram_reserve_bytes') != 0:
        raise ValueError('Fixture violates host_ram_reserve_bytes == 0')
    validate_kr_profile(read(folder / 'profile.json'))
    if sha(folder / 'profile.json') != manifest['profile_sha256']:
        raise ValueError('Frozen Stage5k-R profile changed')
    for rel, expected in manifest['assets_sha256'].items():
        if sha(folder / rel) != expected:
            raise ValueError(f'Frozen Stage5k-R asset changed: {rel}')
    for rel, expected in manifest['code_sha256'].items():
        if sha(ROOT / rel) != expected:
            raise ValueError(f'Frozen Stage5k-R code changed: {rel}')
    if sha(rq.edit.NATIVE) != manifest['native_sha256']:
        raise ValueError('Frozen native evaluator changed')
    return manifest


# -------------------------------------------------------------- case context
class Case:
    def __init__(self, fixture: Path, name: str, obj: str, profile: dict) -> None:
        self.name, self.obj, self.profile = name, obj, profile
        self.fix = fixture / name
        self.orig_path = self.fix / 'original.glb'
        self.orig_sha = sha(self.orig_path)
        self.source = load_mesh(self.orig_path.read_bytes())
        self.source32 = mesh32(self.source)
        self.binding = read(self.fix / 'binding.json')
        self.graph = intent.load(self.fix / 'graph/intent.json', self.source, self.binding)
        self.ann = read(self.fix / 'annotation.json')
        self.pp = read(self.fix / 'engine-profile.json')
        with np.load(self.fix / 'cohorts.npz', allow_pickle=False) as cz:
            self.cohorts = {k: np.asarray(cz[k], dtype=np.int64) for k in COHORTS}
            self.weights = np.asarray(cz['weights'], dtype=np.float64)
        self.layout = organic_v3.plan(self.source, self.graph, self.binding, self.ann, self.pp)
        if not np.array_equal(np.asarray(self.layout['weights'], dtype=np.float64), self.weights):
            raise ValueError(f'{name}: replanned weights differ from frozen cohorts.npz')
        self.locked = self.weights == 0
        self.camera_dict = read(self.fix / 'camera.json')
        self.camera = MaterialCamera.from_dict(self.camera_dict)
        self.cameras = rq.build_cameras_for_object(obj, self.source, self.camera_dict, profile)
        self.ref_alpha = np.asarray(Image.open(self.fix / 'input.png').convert('RGBA'))[:, :, 3] > 127
        self.avg_mat, self.comp_labels = rq._adjacency_average(self.source)
        self.before64 = rq.compute_mesh_coherence(
            self.source, self.cohorts, source_normals=self.source.vertex_normals,
            avg_matrix=self.avg_mat, comp_labels=self.comp_labels)
        self.before32 = rq.compute_mesh_coherence(
            self.source32, self.cohorts, source_normals=self.source32.vertex_normals,
            avg_matrix=self.avg_mat, comp_labels=self.comp_labels)
        self.operations = read(self.fix / 'operations.json')
        self.panda_depths = self.fix / 'prior-protected-depths.npz' if obj == 'panda' else None
        self.comp_maps = self.fix / 'component-maps.npz' if obj == 'panda' else None


def reductions(before: dict, after: dict) -> dict:
    return {c: {m: {'before': before[c][m], 'after': after[c][m],
                    'delta_fraction': float((after[c][m] - before[c][m]) / max(abs(before[c][m]), 1e-300))}
                for m in METRICS} for c in COHORTS}


def full_tolerances(before: dict, after: dict, dihedral: dict, floor: float, profile: dict) -> dict:
    base = rq.evaluate_rest_parent_tolerances(before, after, dihedral, floor, profile)
    extra = {
        'source_normal_residual_non_worsening': all(
            after[c]['normal_residual_source_normal_rms'] <= before[c]['normal_residual_source_normal_rms'] + floor for c in COHORTS),
        'normal_residual_all_cohorts_non_worsening': all(
            after[c]['normal_residual_rms'] <= before[c]['normal_residual_rms'] + floor for c in COHORTS),
        'core_normal_residual_improved_beyond_float32_floor':
            after['core']['normal_residual_rms'] <= before['core']['normal_residual_rms'] - floor,
        'dihedral_eligible_max_ok': dihedral['eligible']['max'] <= 10.0,
    }
    out = dict(base)
    out['base_passed'] = base['passed']
    out['extra'] = {k: bool(v) for k, v in extra.items()}
    out['passed'] = bool(base['passed'] and all(extra.values()))
    return out


def evaluate_mesh(ctx: Case, cand: trimesh.Trimesh, out: Path, source_audits: dict, clearance_profile: dict) -> dict:
    """Export + full structural/protection/silhouette/coherence gates in Float64 and Float32."""
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / 'candidate.npz', vertices=cand.vertices, faces=cand.faces)
    cand.export(out / 'candidate.glb')
    exported = load_mesh((out / 'candidate.glb').read_bytes())
    shutil.copyfile(ctx.orig_path, out / 'delivered.glb')
    delivered_exact = sha(out / 'delivered.glb') == ctx.orig_sha
    cand32 = mesh32(cand)

    audit_root = out / 'audits'
    audit_root.mkdir(parents=True, exist_ok=True)
    audits = dict(source_audits)
    audits['candidate'] = audit_mesh(cand, audit_root / 'candidate')
    audits['candidate_float32'] = audit_mesh(cand32, audit_root / 'candidate_float32')
    orient64 = organic_v3.orientation_path(ctx.source, cand)
    orient32 = organic_v3.orientation_path(ctx.source32, cand32)
    clearance = path.both(ctx.source, cand, clearance_profile)
    inconclusive = sum(int(r['legacy']['inconclusive_pairs']) for r in clearance['receipts'].values())
    unproven = sum(sum(1 for p in r['pairs'] if not p['passed']) for r in clearance['receipts'].values())
    topo_ok = bool(all(
        m.is_volume and m.body_count == ctx.source.body_count and m.euler_number == ctx.source.euler_number
        for m in (ctx.source, ctx.source32, cand, cand32, exported)))
    structural_ok = bool(
        all(a['no_detected_defects'] for a in audits.values()) and topo_ok and orient64['passed'] and orient32['passed']
        and clearance['passed'] and unproven == 0 and inconclusive == 0)

    protection = rq.verify_protected_gates(
        ctx.obj, ctx.source, ctx.source32, cand, exported, ctx.weights, ctx.cameras, ctx.fix / 'reference-buffers.npz',
        ctx.profile, panda_depths_path=ctx.panda_depths, comp_maps_path=ctx.comp_maps)
    silhouettes = rq.compute_multiview_silhouettes(ctx.source32, exported, ctx.cameras, ctx.ref_alpha)
    protected_ok = bool(protection['passed'] and silhouettes['reference']['non_regression_passed'])

    after64 = rq.compute_mesh_coherence(
        cand, ctx.cohorts, source_normals=ctx.source.vertex_normals, avg_matrix=ctx.avg_mat, comp_labels=ctx.comp_labels)
    after32 = rq.compute_mesh_coherence(
        exported, ctx.cohorts, source_normals=ctx.source32.vertex_normals, avg_matrix=ctx.avg_mat, comp_labels=ctx.comp_labels)
    dihedral64 = rq.compute_dihedral_stability(ctx.source, cand, ctx.cohorts)
    dihedral32 = rq.compute_dihedral_stability(ctx.source32, exported, ctx.cohorts)
    disp64 = rq.compute_displacement_distribution(ctx.source, cand, ctx.cohorts)
    disp32 = rq.compute_displacement_distribution(ctx.source32, exported, ctx.cohorts)
    floor = rq.float32_roundtrip_floor(cand)
    tol64 = full_tolerances(ctx.before64, after64, dihedral64, floor, ctx.profile)
    tol32 = full_tolerances(ctx.before32, after32, dihedral32, floor, ctx.profile)
    export_exact = bool(np.array_equal(exported.vertices, cand32.vertices) and np.array_equal(exported.faces, ctx.source.faces))
    return {
        'candidate_sha256': geometry_hash(cand.vertices, cand.faces),
        'candidate_glb_sha256': sha(out / 'candidate.glb'),
        'delivered_original_bytes_exact': delivered_exact,
        'audits': audits,
        'topology_preserved': topo_ok,
        'orientation_canonical': orient64,
        'orientation_float32': orient32,
        'clearance': {'passed': clearance['passed'], 'proofs': clearance['proofs'],
                      'legacy_inconclusive_pairs_total': inconclusive, 'unproven_pairs': unproven},
        'structural_and_path_gates_pass': structural_ok,
        'protection': protection,
        'silhouettes': silhouettes,
        'protected_geometry_and_reference_checks_pass': protected_ok,
        'float32_roundtrip_floor': floor,
        'cohorts_denominators': {k: int(len(v)) for k, v in ctx.cohorts.items()},
        'coherence_before_float64': ctx.before64,
        'coherence_before_float32': ctx.before32,
        'coherence_after_float64': after64,
        'coherence_after_float32': after32,
        'reduction_float64': reductions(ctx.before64, after64),
        'reduction_float32': reductions(ctx.before32, after32),
        'dihedral_float64': dihedral64,
        'dihedral_float32': dihedral32,
        'displacement_float64': disp64,
        'displacement_float32': disp32,
        'tolerances_float64': tol64,
        'tolerances_float32': tol32,
        'local_coherence_and_dihedral_pass': bool(tol64['passed'] and tol32['passed']),
        'export_float32_exact': export_exact,
        '_exported': exported,
        '_cand32': cand32,
    }


def source_validity(ctx: Case, case_out: Path) -> dict:
    root = case_out / 'source_audits'
    root.mkdir(parents=True, exist_ok=True)
    audits = {
        'source': audit_mesh(ctx.source, root / 'source'),
        'source_float32': audit_mesh(ctx.source32, root / 'source_float32'),
    }
    ok = bool(audits['source']['no_detected_defects'] and audits['source_float32']['no_detected_defects']
              and ctx.source.is_volume and ctx.source32.is_volume)
    return {'audits': audits, 'source_valid': ok}


def outcome(*, source_valid, reproducible, structural, protected, local, fresh, delivered_exact) -> dict:
    return rq.classify_outcome(
        source_valid=source_valid, proposal_reproducible=reproducible,
        structural_and_path_gates_pass=structural, protected_geometry_and_reference_checks_pass=protected,
        local_coherence_and_dihedral_pass=local, fresh_session_persistence_and_export_pass=fresh,
        independent_3d_clean_truth_available=False, user_approval_state='pending_user_review',
        delivered_original_bytes_exact=delivered_exact)


# ------------------------------------------------------------ edit utilities
def _oracle(source, mesh, parent, session_root, edit_root, operation, global_weights):
    """Independent transport reconstruction from native output (SliverSafe replay layout)."""
    total = np.zeros_like(source.vertices)
    mass = np.zeros(len(source.vertices))
    for patch in sorted(parent['rest']['patches'], key=lambda p: p['id']):
        name = patch['id']
        members = np.asarray(patch['mapping']['vertex_ids'], int)
        count = len(members)

        def read_native(p):
            with Path(p).open('rb') as stream:
                if stream.read(8) != b'GNSUBD2\0':
                    raise ValueError('Oracle native header')
                nv, ns, nnz, level = struct.unpack('<4I', stream.read(16))
                if ns != count or nv != len(patch['surface']['points']) or level != 4:
                    raise ValueError('Oracle native dimensions')
                stream.seek((ns + 1) * 4 + nnz * (4 + 24), 1)
                return [np.fromfile(stream, '<f8', ns * 3).reshape(ns, 3) for _ in range(3)]

        n0, u0, v0 = read_native(session_root / 'parent-replay/rest-replay' / name / 'native/basis.bin')
        n1, u1, v1 = read_native(edit_root / 'charts' / name / 'basis.bin')

        def frame(u, v):
            x = u / np.sqrt(np.sum(u * u, axis=1))[:, None]
            z = np.cross(u, v)
            z /= np.sqrt(np.sum(z * z, axis=1))[:, None]
            return np.stack([x, np.cross(z, x), z], axis=2)

        if operation['kind'] == 'identity' or (operation['kind'] == 'handle' and operation['chart_id'] != name):
            delta = np.zeros((count, 3))
        else:
            a, b = frame(u0, v0), frame(u1, v1)
            t = np.einsum('nik,njk->nij', b, a)
            source_delta = n1 - n0 + np.einsum('nij,nj->ni', t - np.eye(3), source.vertices[members] - n0)
            extra = np.einsum('nij,nj->ni', t - np.eye(3), mesh.vertices[members] - source.vertices[members])
            delta = global_weights[members, None] * source_delta + extra
        w = np.asarray(patch['weights'])
        total[members] += w[:, None] * delta
        mass[members] += w
    active = (mass > 0) & (global_weights > 0)
    points = mesh.vertices.copy()
    points[active] += total[active] / mass[active, None]
    return trimesh.Trimesh(points, source.faces.copy(), process=False), active


def run_negatives(session, identity_value, orig_path: Path, out_root: Path, specs: list[dict]) -> list[dict]:
    out_root.mkdir(parents=True, exist_ok=True)
    orig_sha = sha(orig_path)
    rows = []
    for spec in specs:
        n_name, expected_sub = spec['name'], spec['expected_reason_substring']
        value = deepcopy(identity_value)
        toks = {'expected_parent_sha256': session.parent_sha256, 'expected_revision': 0}
        if n_name == 'parent-token':
            toks['expected_parent_sha256'] = '0' * 64
        elif n_name == 'revision-token':
            toks['expected_revision'] = 1
        elif n_name == 'parent-rehash':
            value['parent']['detail_receipt']['candidate_sha256'] = '0' * 64
            value['parent_sha256'] = digest(value['parent'])
        elif n_name == 'revision':
            value['revision'] = 2
        elif n_name == 'cage':
            value['charts'][0]['surface']['points'][0][0] += 1e-6
        elif n_name == 'transport':
            value['charts'][0]['receipt']['transport_sha256'] = '0' * 64
        elif n_name == 'result':
            value['result_sha256'] = '0' * 64
        elif n_name == 'profile':
            value['profile']['maximum_frame_rotation_radians'] *= 2.0
        else:
            raise ValueError(f'Unknown negative spec: {n_name}')
        ndir = out_root / n_name
        ndir.mkdir()
        reason = None
        try:
            session.restore(value, ndir / 'replay', **toks)
        except ValueError as err:
            reason = str(err)
        shutil.copyfile(orig_path, ndir / 'delivered.glb')
        row = {
            'name': n_name, 'expected_reason_substring': expected_sub, 'actual_reason': reason,
            'passed': bool(reason is not None and expected_sub in reason),
            'delivered_original_bytes_exact': sha(ndir / 'delivered.glb') == orig_sha,
        }
        jwrite(ndir / 'report.json', row)
        rows.append(row)
    return rows


def run_cand_a_edits(ctx: Case, a_out: Path, parent_atlas: dict, cand_a: trimesh.Trimesh, a_metrics: dict,
                     edit_profile: dict, clearance_profile: dict, specs: list[dict], checks: Checks) -> dict:
    edits_root = a_out / 'edits'
    edits_root.mkdir()
    cand_a32 = a_metrics['_exported']
    core = ctx.cohorts['core']
    rows = []
    negatives = []
    handle_npz = None
    session_dir = a_out / 'session'
    t_sess = time.monotonic()
    with gr.SliverSafeEditSession(parent_atlas, ctx.source, ctx.graph, ctx.binding, edit_profile, session_dir) as session:
        print(f'  [{ctx.name}] cand_a session ready ({time.monotonic() - t_sess:.1f}s)', flush=True)
        base_equal = bool(np.array_equal(session.base_mesh.vertices, cand_a.vertices))
        tokens = {'expected_parent_sha256': session.parent_sha256, 'expected_revision': 0}
        session_parent_sha = session.parent_sha256
        identity_value = None
        for op in ctx.operations:
            kind = op['kind']
            edir = edits_root / kind
            edir.mkdir()
            t0 = time.monotonic()
            val, ecand, fit = session.author(op, edir / 'author', **tokens)
            session.save(edir / 'edit.json', val, **tokens)
            np.savez(edir / 'candidate.npz', vertices=ecand.vertices, faces=ecand.faces)
            ecand.export(edir / 'candidate.glb')
            exported = load_mesh((edir / 'candidate.glb').read_bytes())
            shutil.copyfile(ctx.orig_path, edir / 'delivered.glb')
            delivered_exact = sha(edir / 'delivered.glb') == ctx.orig_sha

            validation = sync.qualify(session, val, ecand, edir / 'validation', clearance_profile=clearance_profile, **tokens)
            unproven = sum(sum(1 for p in r['pairs'] if not p['passed']) for r in validation['clearance']['receipts'].values())

            expected_oracle, active = _oracle(ctx.source, cand_a, parent_atlas, session.root, edir / 'author', op, ctx.weights)
            oracle_max = float(np.linalg.norm(expected_oracle.vertices - ecand.vertices, axis=1).max())
            affine_max = None
            if kind in ('identity', 'translate', 'rotate'):
                affine_pts = rq.prior_edit.affine_oracle(ctx.source, cand_a, op, ctx.weights, active)
                affine_max = float(np.linalg.norm(affine_pts - ecand.vertices, axis=1).max())
            tol_o = float(max(ctx.source.extents)) * 1e-12
            oracle_ok = bool(oracle_max <= tol_o and (affine_max is None or affine_max <= tol_o))

            eval_check = {}
            if kind in ('rotate', 'handle'):
                selected = [val['charts'][0], val['charts'][-1]] if kind == 'rotate' else [next(p for p in val['charts'] if p['id'] == op['chart_id'])]
                for patch in selected:
                    edest = edir / f'evaluator-{patch["id"]}'
                    edest.mkdir()
                    eval_check[patch['id']] = rq.evaluator_agreement(patch['surface'], edest)
            eval_ok = all(e['passed'] for g in eval_check.values() for e in g.values())

            protection = rq.verify_protected_gates(
                ctx.obj, ctx.source, ctx.source32, ecand, exported, ctx.weights, ctx.cameras, ctx.fix / 'reference-buffers.npz',
                ctx.profile, panda_depths_path=ctx.panda_depths, comp_maps_path=ctx.comp_maps)

            transport: dict
            extra_ok = True
            if kind == 'identity':
                identity_value = val
                max_c = float(np.linalg.norm(ecand.vertices - cand_a.vertices, axis=1).max())
                max_f = float(np.linalg.norm(exported.vertices - cand_a32.vertices, axis=1).max())
                transport = {
                    'kind': 'identity', 'max_canonical_diff_vs_cand_a': max_c, 'max_float32_diff_vs_cand_a': max_f,
                    'result_sha_equals_parent': bool(val['result_sha256'] == parent_atlas['result_sha256']),
                    'locked_max_displacement': protection['locked_max_displacement'],
                    'passed': bool(max_c == 0.0 and max_f == 0.0 and val['result_sha256'] == parent_atlas['result_sha256']
                                   and protection['locked_max_displacement'] == 0.0),
                }
                extra_ok = transport['passed']
            elif kind in ('translate', 'rotate'):
                cand_inv, t_inv = rq._transport_inverse(exported, op)
                inv_metrics = rq.compute_mesh_coherence(cand_inv, {'core': core}, avg_matrix=ctx.avg_mat, comp_labels=ctx.comp_labels)['core']
                rest_core = a_metrics['coherence_after_float32']['core']
                tol_bound = float(max(ctx.source.extents)) * 1e-6 + a_metrics['float32_roundtrip_floor']
                diffs = {m: abs(inv_metrics[m] - rest_core[m]) for m in METRICS if m != 'normal_residual_source_normal_rms'}
                di_vs_parent = rq.compute_dihedral_stability(cand_a32, cand_inv, {'core': core}, internal_only=True)['core']
                ref_cam = ctx.cameras['reference']
                t_cam = MaterialCamera(ref_cam.intrinsics.copy(), ref_cam.world_to_camera @ np.linalg.inv(t_inv),
                                       ref_cam.width, ref_cam.height, 'transported_reference', 'transported').validate()
                t_sil = rq.silhouette(exported, t_cam, ctx.ref_alpha, np.ones(ctx.ref_alpha.shape, dtype=bool))['whole']
                sil_fixed = rq.silhouette(exported, ref_cam, ctx.ref_alpha, np.ones(ctx.ref_alpha.shape, dtype=bool))['whole']
                src_sil = a_metrics['silhouettes']['reference']['source_vs_input_png']
                length_ok = bool(all(
                    diffs[m] <= tol_bound
                    for m in ('normal_residual_rms', 'quadratic_plane_fit_residual_rms', 'uniform_laplacian_roughness')
                ))
                sil_ok = bool(sil_fixed['iou'] >= src_sil['iou'] and t_sil['iou'] >= src_sil['iou'] - 1e-3)
                transport = {
                    'kind': kind, 'gated': True,
                    'note': 'Length-unit coherence diffs checked against tol_bound; cotangent (1/L) reported informatively per Stage5k precedent; fixed-camera non-regression and 1e-3 transported-camera tolerance checked.',
                    'transported_core_metrics': inv_metrics, 'metric_diffs_vs_cand_a_core': diffs,
                    'tolerance_bound': tol_bound,
                    'length_metrics_within_bound': length_ok,
                    'all_diffs_within_bound': bool(all(d <= tol_bound for d in diffs.values())),
                    'dihedral_core_internal_vs_cand_a': di_vs_parent,
                    'fixed_camera_silhouette_vs_input_png': sil_fixed,
                    'transported_silhouette_vs_input_png': t_sil,
                    'transported_silhouette_delta_vs_source': float(t_sil['iou'] - src_sil['iou']),
                    'transported_silhouette_non_regression': sil_ok,
                    'passed': bool(length_ok and sil_ok),
                }
                extra_ok = transport['passed']
            else:
                disp_vs_parent = rq.compute_displacement_distribution(cand_a32, exported, ctx.cohorts)
                di_vs_parent = rq.compute_dihedral_stability(cand_a32, exported, ctx.cohorts)
                h_sil = rq.compute_multiview_silhouettes(ctx.source32, exported, ctx.cameras, ctx.ref_alpha)
                transport = {
                    'kind': 'handle', 'displacement_vs_cand_a': disp_vs_parent, 'dihedral_vs_cand_a': di_vs_parent,
                    'silhouettes': h_sil,
                    'bounded_movement_ok': bool(fit['passed'] and fit['visible_edit_extent_fraction'] >= edit_profile['minimum_visible_edit_extent_fraction']),
                    'passed': bool(fit['passed'] and protection['passed'] and h_sil['reference']['non_regression_passed']),
                }
                extra_ok = transport['passed']

            struct_ok = bool(validation['structurally_qualified'] and oracle_ok and eval_ok and unproven == 0 and protection['passed'])
            erow = {
                'kind': kind,
                'candidate_sha256': val['result_sha256'],
                'structurally_qualified': struct_ok,
                'validation_qualified': validation['structurally_qualified'],
                'oracle': {'canonical_maximum': oracle_max, 'affine_maximum': affine_max, 'passed': oracle_ok},
                'fit': fit,
                'validation_summary': {
                    'structurally_qualified': validation['structurally_qualified'],
                    'clearance_passed': validation['clearance']['passed'],
                    'clearance_proofs': validation['clearance'].get('proofs'),
                    'unproven_pairs': unproven,
                },
                'evaluator': eval_check,
                'protection': protection,
                'transport_invariance': transport,
                'delivered_original_bytes_exact': delivered_exact,
                'edit_gate_passed': bool(struct_ok and extra_ok and delivered_exact),
                'seconds': time.monotonic() - t0,
            }
            jwrite(edir / 'report.json', erow)
            rows.append(erow)
            checks.add(f'{ctx.name}.cand_a.edit.{kind}', erow['edit_gate_passed'],
                       {'struct': struct_ok, 'oracle': oracle_ok, 'eval': eval_ok, 'unproven': unproven,
                        'protection': protection['passed'], 'extra': extra_ok, 'delivered': delivered_exact})
            print(json.dumps({'edit_done': ctx.name, 'kind': kind, 'gate': erow['edit_gate_passed'], 'seconds': round(erow['seconds'], 1)}), flush=True)
            if kind == 'handle':
                handle_npz = edir / 'candidate.npz'

        negatives = run_negatives(session, identity_value, ctx.orig_path, a_out / 'negatives', specs)
    session_closed = bool(session.closed and not session._charts and session._base_mesh is None)

    fresh_dir = a_out / 'fresh_session'
    fresh_dir.mkdir()
    with gr.SliverSafeEditSession(deepcopy(parent_atlas), ctx.source, ctx.graph, ctx.binding, edit_profile, fresh_dir / 'session') as fresh:
        toks = {'expected_parent_sha256': fresh.parent_sha256, 'expected_revision': 0}
        same_parent = fresh.parent_sha256 == session_parent_sha
        loaded = fresh.load(edits_root / 'handle/edit.json', **toks)
        restored, _ = fresh.restore(loaded, fresh_dir / 'replay', **toks)
        saved = family.load_npz(handle_npz)
        fresh_exact = bool(np.array_equal(restored.vertices, saved.vertices))
    fresh_closed = bool(fresh.closed and not fresh._charts and fresh._base_mesh is None)
    closed_rejects = False
    try:
        fresh.restore(loaded, fresh_dir / 'after_close', **toks)
    except ValueError:
        closed_rejects = True
    fresh_persist = {
        'same_parent_sha256': same_parent, 'exact_restore': fresh_exact, 'closed_cleanly': fresh_closed,
        'rejects_after_close': closed_rejects, 'passed': bool(same_parent and fresh_exact and fresh_closed and closed_rejects),
    }
    return {
        'edits': rows,
        'base_mesh_equals_cand_a': base_equal,
        'all_edits_gate_passed': bool(all(e['edit_gate_passed'] for e in rows)),
        'edits_qualified': f"{sum(e['edit_gate_passed'] for e in rows)}/{len(rows)}",
        'all_edits_structurally_qualified': bool(all(e['structurally_qualified'] for e in rows)),
        'all_edits_delivered_original_bytes_exact': bool(all(e['delivered_original_bytes_exact'] for e in rows)),
        'session_closed': session_closed,
        'fresh_session_persistence': fresh_persist,
        'stale_token_and_tamper_negatives': negatives,
        'negatives_rejected': f"{sum(n['passed'] for n in negatives)}/{len(negatives)}",
    }


# --------------------------------------------------------------- per case
def run_case(ctx: Case, fixture: Path, out: Path, profile: dict, edit_profile: dict, clearance_profile: dict,
             checks: Checks) -> dict:
    case_out = out / ctx.name
    case_out.mkdir()
    specs = profile['controls']['stale_token_and_tamper_session_negatives']
    bound_dir = ctx.fix / 'baseline-stage5k'
    bound = read(bound_dir / 'report-case.json')
    bound_rest = bound['primary_case']['rest_parent']
    print(f'== {ctx.name} source audits', flush=True)
    sv = source_validity(ctx, case_out)
    checks.add(f'{ctx.name}.source_valid', sv['source_valid'])

    # ---- baseline_stage5k (bound; no re-fit) --------------------------------------------------
    print(f'== {ctx.name} baseline_stage5k', flush=True)
    base_dir = case_out / 'baseline_stage5k'
    base_dir.mkdir()
    for f in ('candidate.npz', 'candidate.glb'):
        shutil.copyfile(bound_dir / f, base_dir / f)
    shutil.copyfile(ctx.orig_path, base_dir / 'delivered.glb')
    base_deliv_exact = sha(base_dir / 'delivered.glb') == ctx.orig_sha
    manifest = read(fixture / 'fixture.json')
    live_files = {}
    for f in ('candidate.npz', 'candidate.glb', 'delivered.glb', 'atlas.json'):
        live = sha(S5K_FINAL / ctx.name / 'rest_parent' / f)
        live_files[f] = {'live_stage5k_sha256': live,
                         'fixture_sha256': manifest['cases'][ctx.name]['baseline_stage5k']['rest_parent_files_sha256'][f]}
        live_files[f]['match'] = live == live_files[f]['fixture_sha256']
    live_report_sha = sha(S5K_FINAL / 'report.json')
    base_glb = load_mesh((base_dir / 'candidate.glb').read_bytes())
    base_npz = family.load_npz(base_dir / 'candidate.npz')
    b_after32 = rq.compute_mesh_coherence(base_glb, ctx.cohorts, source_normals=ctx.source32.vertex_normals,
                                          avg_matrix=ctx.avg_mat, comp_labels=ctx.comp_labels)
    b_dih32 = rq.compute_dihedral_stability(ctx.source32, base_glb, ctx.cohorts)
    b_floor = rq.float32_roundtrip_floor(base_npz)
    b_tol = rq.evaluate_rest_parent_tolerances(ctx.before32, b_after32, b_dih32, b_floor, profile)
    cot_b = ctx.before32['core']['cotangent_laplacian_roughness']
    cot_a = b_after32['core']['cotangent_laplacian_roughness']
    bound_outcome = bound['per_case_outcome_classification']
    max_diff = 0.0
    for c in COHORTS:
        for m in METRICS:
            max_diff = max(max_diff, abs(b_after32[c][m] - bound_rest['coherence_after_float32'][c][m]))
        for k in ('p50', 'p95', 'max', 'rms'):
            max_diff = max(max_diff, abs(b_dih32[c][k] - bound_rest['dihedral_stability'][c][k]))
    baseline = {
        'bound_report_sha256': live_report_sha,
        'bound_files': live_files,
        'candidate_geometry_sha256': manifest['cases'][ctx.name]['baseline_stage5k']['candidate_geometry_sha256'],
        'refit_performed': False,
        'recomputed_cotangent_core_before': cot_b,
        'recomputed_cotangent_core_after': cot_a,
        'recomputed_cotangent_core_delta_fraction': float(cot_a / cot_b - 1.0),
        'recomputed_dihedral_float32': b_dih32,
        'recomputed_coherence_after_float32': b_after32,
        'recomputed_tolerances': b_tol,
        'recompute_vs_bound_max_abs_diff': max_diff,
        'bound_outcome_classification': bound_outcome,
        'outcome_classification': bound_outcome,
        'delivered_original_bytes_exact': base_deliv_exact,
    }
    checks.add(f'{ctx.name}.baseline.bound_files_live_match', all(v['match'] for v in live_files.values()) and live_report_sha == manifest['stage5k_report_sha256'])
    checks.add(f'{ctx.name}.baseline.recompute_matches_bound', max_diff <= 1e-9, max_diff)
    checks.add(f'{ctx.name}.baseline.delivered_exact', base_deliv_exact)
    if ctx.name == 'panda-body':
        checks.add('panda-body.baseline.reproduces_bound_fail',
                   bound_outcome['declared_real_quality_criteria'] == 'fail' and not b_tol['passed']
                   and abs(cot_a / cot_b - 1.0 - 0.3677) < 5e-4 and abs(b_dih32['core']['max'] - 47.716) < 5e-3,
                   {'cot_delta': cot_a / cot_b - 1.0, 'dihedral_core_max': b_dih32['core']['max']})
    else:
        checks.add('car-hood.baseline.reproduces_bound_review_required',
                   bound_outcome['declared_real_quality_criteria'] == 'review_required_no_independent_3d_truth' and b_tol['passed'],
                   {'criteria': bound_outcome['declared_real_quality_criteria']})
    jwrite(base_dir / 'report.json', baseline)

    # ---- candidate_a_sliver_safe ----------------------------------------------------------------
    print(f'== {ctx.name} candidate_a', flush=True)
    a_out = case_out / 'cand_a'
    a_out.mkdir()
    t0 = time.monotonic()
    parent_in = read(bound_dir / 'atlas.json')
    rest_parent = family.load_npz(bound_dir / 'candidate.npz')
    cand_a, parent_atlas, rec_a = gr.propose_sliver_safe_baseline(
        ctx.source, ctx.graph, ctx.binding, ctx.ann, parent_in, rest_parent, ctx.layout, ctx.pp, edit_profile,
        clearance_profile=clearance_profile)
    t_prop_a = time.monotonic() - t0
    print(f'  propose_sliver_safe_baseline {t_prop_a:.1f}s choice={rec_a["choice"]}', flush=True)
    jwrite(a_out / 'atlas.json', parent_atlas)
    reloaded_ok = digest(read(a_out / 'atlas.json')) == digest(parent_atlas)
    jwrite(a_out / 'receipt.json', rec_a)
    a_metrics = evaluate_mesh(ctx, cand_a, a_out, sv['audits'], clearance_profile)
    checks.add(f'{ctx.name}.cand_a.choice_proposal_moved', rec_a['choice'] == 'proposal' and rec_a['regularization']['moved_vertices'] > 0,
               {'choice': rec_a['choice'], 'moved': rec_a['regularization']['moved_vertices']})
    checks.add(f'{ctx.name}.cand_a.atlas_json_digest_roundtrip', reloaded_ok)
    checks.add(f'{ctx.name}.cand_a.structural_path', a_metrics['structural_and_path_gates_pass'])
    checks.add(f'{ctx.name}.cand_a.protection_silhouette', a_metrics['protected_geometry_and_reference_checks_pass'])
    checks.add(f'{ctx.name}.cand_a.tolerances_float64', a_metrics['tolerances_float64']['passed'], a_metrics['tolerances_float64'])
    checks.add(f'{ctx.name}.cand_a.tolerances_float32', a_metrics['tolerances_float32']['passed'], a_metrics['tolerances_float32'])
    checks.add(f'{ctx.name}.cand_a.export_float32_exact', a_metrics['export_float32_exact'])
    checks.add(f'{ctx.name}.cand_a.delivered_exact', a_metrics['delivered_original_bytes_exact'])
    edits = run_cand_a_edits(ctx, a_out, parent_atlas, cand_a, a_metrics, edit_profile, clearance_profile, specs, checks)
    checks.add(f'{ctx.name}.cand_a.session_base_equals_candidate', edits['base_mesh_equals_cand_a'])
    checks.add(f'{ctx.name}.cand_a.edits_4_of_4', edits['all_edits_gate_passed'] and len(edits['edits']) == 4, edits['edits_qualified'])
    checks.add(f'{ctx.name}.cand_a.session_closed', edits['session_closed'])
    checks.add(f'{ctx.name}.cand_a.fresh_session_persistence', edits['fresh_session_persistence']['passed'], edits['fresh_session_persistence'])
    checks.add(f'{ctx.name}.cand_a.negatives_rejected', all(n['passed'] and n['delivered_original_bytes_exact'] for n in edits['stale_token_and_tamper_negatives'])
               and len(edits['stale_token_and_tamper_negatives']) == len(specs), edits['negatives_rejected'])
    a_outcome = outcome(
        source_valid=sv['source_valid'], reproducible=edits['base_mesh_equals_cand_a'],
        structural=bool(a_metrics['structural_and_path_gates_pass'] and edits['all_edits_structurally_qualified']),
        protected=bool(a_metrics['protected_geometry_and_reference_checks_pass'] and all(e['protection']['passed'] for e in edits['edits'])),
        local=a_metrics['local_coherence_and_dihedral_pass'],
        fresh=bool(edits['all_edits_gate_passed'] and edits['session_closed'] and edits['fresh_session_persistence']['passed']
                   and a_metrics['export_float32_exact'] and reloaded_ok),
        delivered_exact=bool(a_metrics['delivered_original_bytes_exact'] and edits['all_edits_delivered_original_bytes_exact']))
    cand_a_report = {
        'receipt': rec_a, 'seconds_propose': t_prop_a,
        **{k: v for k, v in a_metrics.items() if not k.startswith('_')},
        'bounded_edits': edits, 'outcome_classification': a_outcome,
    }
    jwrite(a_out / 'report.json', cand_a_report)

    # ---- candidate_b_reference_artist_redraw ----------------------------------------------------
    print(f'== {ctx.name} candidate_b', flush=True)
    b_out = case_out / 'cand_b'
    b_out.mkdir()
    rgba = Image.open(ctx.fix / 'input.png').convert('RGBA')
    ref = rc.from_single_image(ctx.source, rgba, ctx.camera)
    rc.validate_confidence_bundle(ref, ctx.source)
    np.savez(
        b_out / 'ref-confidence.npz',
        **{name: ref[name] for name in rc.CHANNEL_NAMES},
        schema=np.array(ref['schema']), mode=np.array(ref['mode']),
        source_sha256=np.array(ref['source_sha256']), bundle_sha256=np.array(ref['bundle_sha256']),
        host_ram_reserve_bytes=np.array(int(ref['host_ram_reserve_bytes'])),
        view_count=np.array(int(ref['view_count'])))
    jwrite(b_out / 'ref-confidence-summary.json', rc.to_json_summary(ref))
    prm = profile['candidates']['reference_artist_redraw']['parameters']
    prof_b = {
        'maximum_movement_extent_fraction': prm['maximum_movement_extent_fraction'],
        'target_max_dihedral_delta_degrees': prm['target_max_dihedral_delta_degrees'],
        'selection': dict(ctx.pp['selection'], maximum_movement_extent_fraction=prm['maximum_movement_extent_fraction']),
    }
    t0 = time.monotonic()
    cand_b, rec_b = gr.propose_reference_artist_redraw(ctx.source, ctx.graph, ctx.binding, ctx.ann, ref, prof_b,
                                                       clearance_profile=clearance_profile)
    t_prop_b = time.monotonic() - t0
    print(f'  propose_reference_artist_redraw {t_prop_b:.1f}s choice={rec_b["choice"]}', flush=True)
    rec_b_slim = {k: v for k, v in rec_b.items() if k not in ('core_vertices', 'collar_vertices', 'moved_vertices')}
    for k in ('core_vertices', 'collar_vertices', 'moved_vertices'):
        rec_b_slim[f'{k}_count'] = len(rec_b[k])
        rec_b_slim[f'{k}_sha256'] = hashlib.sha256(np.asarray(rec_b[k], dtype='<i8').tobytes()).hexdigest()
    jwrite(b_out / 'receipt.json', rec_b_slim)
    b_metrics = evaluate_mesh(ctx, cand_b, b_out, sv['audits'], clearance_profile)

    # determinism: fresh replay of confidence + redraw
    ref2 = rc.from_single_image(ctx.source, rgba, ctx.camera)
    cand_b2, rec_b2 = gr.propose_reference_artist_redraw(ctx.source, ctx.graph, ctx.binding, ctx.ann, ref2, prof_b,
                                                         clearance_profile=clearance_profile)
    b_repro = bool(ref2['bundle_sha256'] == ref['bundle_sha256'] and np.array_equal(cand_b2.vertices, cand_b.vertices)
                   and rec_b2['candidate_sha256'] == rec_b['candidate_sha256'])
    reload_npz = family.load_npz(b_out / 'candidate.npz')
    b_reload_exact = bool(np.array_equal(reload_npz.vertices, cand_b.vertices))
    b_fresh = bool(b_metrics['export_float32_exact'] and b_reload_exact and b_metrics['audits']['candidate_float32']['no_detected_defects']
                   and b_metrics['protection']['exact_float32_locks'])
    disp = np.linalg.norm(cand_b.vertices - ctx.source.vertices, axis=1)
    extent = float(max(ctx.source.extents))
    smooth_ids = ctx.cohorts['eligible'][ref['smooth_redraw_confidence'][ctx.cohorts['eligible']] > 0.5]
    detail_ids = ctx.cohorts['eligible'][ref['detail_boost_confidence'][ctx.cohorts['eligible']] > 0.2]

    def _rms(a): return float(np.sqrt(np.mean(a * a))) if len(a) else 0.0
    telemetry = {
        'maximum_movement_extent_fraction_measured': float(disp.max() / extent),
        'maximum_movement_extent_fraction_budget': prm['maximum_movement_extent_fraction'],
        'smooth_high_confidence_vertices': int(len(smooth_ids)), 'smooth_high_confidence_rms_disp': _rms(disp[smooth_ids]),
        'detail_boost_vertices': int(len(detail_ids)), 'detail_boost_rms_disp': _rms(disp[detail_ids]),
        'bump_reduction_receipt': rec_b.get('bump_reduction'),
        'bump_reduction_float64_independent': b_metrics['reduction_float64'],
        'bump_reduction_float32_independent': b_metrics['reduction_float32'],
        'confidence_summary': rc.to_json_summary(ref),
    }
    checks.add(f'{ctx.name}.cand_b.choice_proposal', rec_b['choice'] == 'proposal' and len(rec_b['moved_vertices']) > 0,
               {'choice': rec_b['choice']})
    checks.add(f'{ctx.name}.cand_b.movement_within_budget', float(disp.max() / extent) <= prm['maximum_movement_extent_fraction'] + 1e-12,
               float(disp.max() / extent))
    checks.add(f'{ctx.name}.cand_b.deterministic_replay', b_repro)
    checks.add(f'{ctx.name}.cand_b.structural_path', b_metrics['structural_and_path_gates_pass'])
    checks.add(f'{ctx.name}.cand_b.protection_silhouette', b_metrics['protected_geometry_and_reference_checks_pass'])
    checks.add(f'{ctx.name}.cand_b.tolerances_float64', b_metrics['tolerances_float64']['passed'], b_metrics['tolerances_float64'])
    checks.add(f'{ctx.name}.cand_b.tolerances_float32', b_metrics['tolerances_float32']['passed'], b_metrics['tolerances_float32'])
    checks.add(f'{ctx.name}.cand_b.export_reload_exact', b_fresh)
    checks.add(f'{ctx.name}.cand_b.delivered_exact', b_metrics['delivered_original_bytes_exact'])
    b_outcome = outcome(
        source_valid=sv['source_valid'], reproducible=b_repro,
        structural=b_metrics['structural_and_path_gates_pass'], protected=b_metrics['protected_geometry_and_reference_checks_pass'],
        local=b_metrics['local_coherence_and_dihedral_pass'], fresh=b_fresh,
        delivered_exact=b_metrics['delivered_original_bytes_exact'])
    cand_b_report = {
        'receipt': rec_b_slim, 'seconds_propose': t_prop_b, 'profile_parameters': prof_b,
        'ref_confidence_bundle_sha256': ref['bundle_sha256'],
        'ref_confidence_files': {'npz_sha256': sha(b_out / 'ref-confidence.npz'), 'summary_sha256': sha(b_out / 'ref-confidence-summary.json')},
        'deterministic_replay': b_repro,
        'no_bounded_edit_session_note': 'Candidate (b) is a single redraw proposal; field 6 is evaluated on exported Float32 GLB + fresh canonical reload, not on a SliverSafeEditSession.',
        'telemetry': telemetry,
        **{k: v for k, v in b_metrics.items() if not k.startswith('_')},
        'outcome_classification': b_outcome,
    }
    jwrite(b_out / 'report.json', cand_b_report)

    case_outcomes = {
        'baseline_stage5k': bound_outcome,
        'candidate_a_sliver_safe': a_outcome,
        'candidate_b_reference_artist_redraw': b_outcome,
    }
    report = {
        'case': ctx.name, 'object': ctx.obj, 'source_audits_valid': sv['source_valid'],
        'baseline_stage5k': baseline,
        'candidate_a_sliver_safe': cand_a_report,
        'candidate_b_reference_artist_redraw': cand_b_report,
        'outcome_classification': case_outcomes,
    }
    jwrite(case_out / 'report.json', report)
    # keep heavy objects out of the aggregate
    for k in ('audits',):
        pass
    return {
        'report': report, 'a_metrics': a_metrics, 'b_metrics': b_metrics, 'edits': edits,
        'cand_a': cand_a, 'parent_atlas_sha': parent_atlas['result_sha256'],
    }


# ---------------------------------------------------------------- controls
def run_controls(fixture: Path, out: Path, profile: dict, ctxs: dict[str, Case], results: dict, checks: Checks) -> dict:
    cdir = out / 'controls'
    cdir.mkdir()

    # identity control
    ident = {'name': 'identity-control', 'kind': 'positive', 'cases': {}}
    for name, res in results.items():
        e0 = res['edits']['edits'][0]
        t = e0['transport_invariance']
        ident['cases'][name] = {
            'identity_kind': e0['kind'],
            'equals_cand_a_canonical': t['max_canonical_diff_vs_cand_a'] == 0.0,
            'equals_cand_a_float32': t['max_float32_diff_vs_cand_a'] == 0.0,
            'locks_max_displacement': t['locked_max_displacement'],
            'passed': bool(e0['kind'] == 'identity' and t['passed'] and t['locked_max_displacement'] == 0.0),
        }
    ident['passed'] = all(c['passed'] for c in ident['cases'].values())
    jwrite(cdir / 'identity_control.json', ident)
    checks.add('control.identity', ident['passed'], ident)

    # feature preservation control (cand a, cand b, and every cand_a edit)
    feat = {'name': 'intentional-feature-preservation-control', 'kind': 'positive', 'cases': {}}
    for name, res in results.items():
        ctx = ctxs[name]
        cases = {'candidate_a': res['a_metrics']['protection'], 'candidate_b': res['b_metrics']['protection']}
        for e in res['edits']['edits']:
            cases[f'candidate_a_edit_{e["kind"]}'] = e['protection']
        row = {k: {'passed': v['passed'], 'locked_max_displacement': v['locked_max_displacement'],
                   'unowned_reference_depths_exact': v['unowned_reference_depths_exact']} for k, v in cases.items()}
        topo_row = {}
        for label, m in (('candidate_a', res['a_metrics']['_exported']), ('candidate_b', res['b_metrics']['_exported'])):
            topo_row[label] = {'euler': int(m.euler_number), 'components': int(m.body_count)}
        if ctx.obj == 'panda':
            row['front_depth_rois_exact'] = {k: {kk: bool(vv['exact_equal']) for kk, vv in v['front_depth_rois'].items()}
                                             for k, v in cases.items()}
            row['inner_shells_passed'] = {k: [bool(s['passed']) for s in v['inner_cavity_shells']] for k, v in cases.items()}
            ok = bool(all(v['passed'] for v in cases.values())
                      and all(all(r.values()) for r in row['front_depth_rois_exact'].values())
                      and all(len(s) == 3 and all(s) for s in row['inner_shells_passed'].values())
                      and all(len(next(iter(row['front_depth_rois_exact'].values()))) == 4 for _ in (0,)))
        else:
            row['euler'] = topo_row
            ok = bool(all(v['passed'] for v in cases.values()) and all(t['euler'] == -18 and t['components'] == 1 for t in topo_row.values()))
        row['passed'] = ok
        feat['cases'][name] = row
    feat['passed'] = all(c['passed'] for c in feat['cases'].values())
    jwrite(cdir / 'intentional_feature_preservation.json', feat)
    checks.add('control.feature_preservation', feat['passed'])

    # broad Laplacian over-smoothing negative control (re-run)
    p = ctxs['panda-body']
    broad = rq.run_broad_laplacian_negative_control(
        p.source, p.source32, p.orig_path, p.camera, p.ref_alpha, p.fix / 'prior-protected-depths.npz', profile,
        cdir / 'broad_laplacian_oversmoothing')
    checks.add('control.broad_laplacian_rejected', broad['passed'] and broad['choice'] == 'preserve-source'
               and set(broad['violated_rois']) >= {'left_eye', 'right_eye', 'nose_mouth'}, broad['violated_rois'])

    # retained invalid source controls
    invalid = rq._evaluate_invalid_controls(fixture, cdir, profile)
    checks.add('control.invalid_sources_rejected', all(c['passed'] and c['choice'] == 'reject-control' for c in invalid)
               and sorted(c['seed'] for c in invalid) == [1103, 2909], [c['seed'] for c in invalid])

    # stale/tamper negatives (SliverSafeEditSession)
    neg = {}
    for name, res in results.items():
        rows = res['edits']['stale_token_and_tamper_negatives']
        neg[name] = {'rejected': f"{sum(n['passed'] for n in rows)}/{len(rows)}", 'rows': rows}
    panda_rows = neg['panda-body']['rows']
    total_rej = sum(n['passed'] for r in neg.values() for n in r['rows'])
    total = sum(len(r['rows']) for r in neg.values())
    neg_ctrl = {
        'name': 'stale-token-and-tamper-negatives', 'kind': 'negative',
        'per_case': neg, 'total_rejected': f'{total_rej}/{total}',
        'required_8_of_8_per_object_satisfied': all(len(r['rows']) == 8 and all(n['passed'] for n in r['rows']) for r in neg.values()),
        'passed': bool(total_rej == total and all(len(r['rows']) == 8 for r in neg.values())),
    }
    jwrite(cdir / 'stale_token_and_tamper_negatives.json', neg_ctrl)
    checks.add('control.stale_tamper_negatives_8_of_8_per_object', neg_ctrl['passed'], neg_ctrl['total_rejected'])
    return {
        'identity_control': ident,
        'intentional_feature_preservation_control': feat,
        'synthetic_broad_laplacian_oversmoothing_negative_control': broad,
        'retained_invalid_source_controls': invalid,
        'stale_token_and_tamper_session_negatives': panda_rows,
        'stale_token_and_tamper_negatives_all': neg_ctrl,
    }


def delivery_sweep(fixture: Path, out: Path, profile: dict, checks: Checks) -> dict:
    expected = {
        'panda-body': profile['bindings']['real_objects']['panda']['original_glb']['sha256'],
        'car-hood': profile['bindings']['real_objects']['car']['original_glb']['sha256'],
        'controls/broad_laplacian_oversmoothing': profile['bindings']['real_objects']['panda']['original_glb']['sha256'],
    }
    for ctrl in profile['controls']['retained_invalid_source_controls']:
        expected[f'controls/invalid-{ctrl["seed"]}'] = ctrl['input_glb_sha256']
    rows = []
    for p in sorted(out.rglob('delivered.glb')):
        rel = p.relative_to(out).as_posix()
        key = next((k for k in expected if rel.startswith(k + '/')), None)
        actual = sha(p)
        rows.append({'path': rel, 'sha256': actual, 'expected_sha256': expected.get(key), 'byte_exact': bool(key and actual == expected[key])})
    ok = bool(rows and all(r['byte_exact'] for r in rows))
    checks.add('delivery.all_delivered_glbs_byte_exact', ok, {'count': len(rows), 'bad': [r['path'] for r in rows if not r['byte_exact']]})
    originals_ok = True
    for case_name, obj in CASES:
        originals_ok &= sha(fixture / case_name / 'original.glb') == profile['bindings']['real_objects'][obj]['original_glb']['sha256']
    checks.add('delivery.original_glbs_unmodified', originals_ok)
    return {'total_files': len(rows), 'all_byte_exact': ok, 'originals_unmodified': bool(originals_ok), 'files': rows}


# --------------------------------------------------------------------- run
def run(fixture: Path, output: Path) -> None:
    manifest = load_fixture(fixture)
    profile = read(fixture / 'profile.json')
    edit_profile = read(fixture / 'edit-profile.json')
    clearance_profile = read(fixture / 'clearance-profile.json')
    if clearance_profile != gr._DEFAULT_CLEARANCE_PROFILE:
        raise ValueError('Frozen clearance profile differs from guided_redraw_v3 default')
    output.mkdir(parents=True, exist_ok=False)
    checks = Checks()
    t_start = time.monotonic()
    ctxs: dict[str, Case] = {}
    results: dict[str, dict] = {}
    with family.Resources() as resources:
        for case_name, obj_name in CASES:
            ctxs[case_name] = Case(fixture, case_name, obj_name, profile)
            results[case_name] = run_case(ctxs[case_name], fixture, output, profile, edit_profile, clearance_profile, checks)
            print(json.dumps({'case_done': case_name, 'elapsed_s': round(time.monotonic() - t_start, 1),
                              'failed_checks_so_far': len(checks.failed)}), flush=True)
        controls = run_controls(fixture, output, profile, ctxs, results, checks)
        delivery = delivery_sweep(fixture, output, profile, checks)
    load_fixture(fixture)

    per_case = {n: r['report']['outcome_classification'] for n, r in results.items()}
    overall = {}
    for cand in ('baseline_stage5k', 'candidate_a_sliver_safe', 'candidate_b_reference_artist_redraw'):
        rows = [per_case[n][cand] for n in per_case]
        if cand == 'baseline_stage5k':
            bound = read(fixture / 'stage5k-final-report.json')
            overall[cand] = bound['outcome_classification']
        else:
            overall[cand] = outcome(
                source_valid=all(o['source_valid'] for o in rows),
                reproducible=all(o['proposal_reproducible'] for o in rows),
                structural=all(o['structural_and_path_gates_pass'] for o in rows),
                protected=all(o['protected_geometry_and_reference_checks_pass'] for o in rows),
                local=all(o['local_coherence_and_dihedral_tolerances_pass'] for o in rows),
                fresh=all(o['fresh_session_persistence_and_export_pass'] for o in rows),
                delivered_exact=all(o['delivered_original_bytes_exact'] for o in rows))
    for cand, o in overall.items():
        checks.add(f'outcome.{cand}.safety_invariants',
                   o['product_approved'] is False and o['real_delivery_activated'] is False
                   and o['user_approval_state'] == 'pending_user_review' and o['independent_3d_clean_truth_available'] is False
                   and o['delivered_original_bytes_exact'] is True, o)
    for cand in ('candidate_a_sliver_safe', 'candidate_b_reference_artist_redraw'):
        checks.add(f'outcome.{cand}.review_required_no_independent_3d_truth',
                   overall[cand]['declared_real_quality_criteria'] == 'review_required_no_independent_3d_truth',
                   overall[cand]['declared_real_quality_criteria'])
    checks.add('ram.host_ram_reserve_bytes_zero', manifest['host_ram_reserve_bytes'] == 0 and resources.data['available_ram_reserve_bytes'] == 0)

    primary = {}
    for n, r in results.items():
        primary[n] = r['report']
    final = {
        'schema': 'genie.stage5kr.real-redraw-results',
        'version': 1,
        'fixture_sha256': sha(fixture / 'fixture.json'),
        'profile_sha256': manifest['profile_sha256'],
        'declaration_commit': manifest['declaration_commit'],
        'host_ram_reserve_bytes': 0,
        'resources': resources.data,
        'seconds': time.monotonic() - t_start,
        'primary_cases': primary,
        'controls': controls,
        'per_case_outcome_classification': per_case,
        'outcome_classification': overall,
        'delivery': delivery,
        'all_delivered_glbs_byte_exact': delivery['all_byte_exact'],
        'delivered_original_bytes_exact': delivery['all_byte_exact'],
        'checks_total': len(checks.rows),
        'failed_checks': len(checks.failed),
        'failed_check_names': [r['name'] for r in checks.failed],
        'checks': checks.rows,
        'user_approval_state': 'pending_user_review',
        'independent_3d_clean_truth_available': False,
        'product_approved': False,
        'real_delivery_activated': False,
    }
    jwrite(output / 'report.json', final)
    print(json.dumps({
        'status': 'completed', 'seconds': final['seconds'], 'report_sha256': sha(output / 'report.json'),
        'checks_total': final['checks_total'], 'failed_checks': final['failed_checks'],
        'failed_check_names': final['failed_check_names'],
        'overall_criteria': {k: v['declared_real_quality_criteria'] for k, v in overall.items()},
        'all_delivered_glbs_byte_exact': delivery['all_byte_exact'], 'delivered_count': delivery['total_files'],
        'product_approved': False, 'real_delivery_activated': False,
    }), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['freeze', 'run'])
    parser.add_argument('--fixture', type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument('--output', type=Path, default=None)
    args = parser.parse_args()
    if args.action == 'freeze':
        out = (args.output or DEFAULT_FIXTURE).resolve()
        with family.Resources() as resource:
            freeze(out)
        jwrite(out / 'freeze-resources.json', resource.data)
    else:
        run(args.fixture.resolve(), (args.output or DEFAULT_OUTPUT).resolve())


if __name__ == '__main__':
    main()
