"""Stage5k independent real-object quality freeze, baseline reproduction, and controls.

Enforces docs/agent/RAM_POLICY.md (host_ram_reserve_bytes == 0; no arbitrary
host-RAM admission/abort/downgrade guards; passive telemetry and MemoryError
propagation only). Never modifies original.glb or activates unapproved real
deliveries.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

for _env_key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[_env_key] = '1'

import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import trimesh

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from genie3d_api.materials.observations import MaterialCamera, look_at_camera, render_buffers, render_preview
from genie3d_api.surfaces import (
    detail_atlas_v3 as detail,
    edited_detail_v3 as edit,
    intent,
    organic_v3,
    path_clearance_v3 as path,
    representation_v3 as rep,
    synchronized_edit_v3 as sync,
)
from genie3d_api.surfaces.analysis_v3 import geometry_hash
from genie3d_api.surfaces.autocorrect import digest
from genie3d_api.surfaces.document import load_mesh
from genie3d_api.surfaces.validity_v2 import audit_mesh
from scripts.diagnostics import (
    surface_v3_edited_detail_verify as prior_edit,
    surface_v3_organic_family_verify as family,
    surface_v3_real_verify as real_diag,
)
from scripts.diagnostics.surface_v2_relief_verify import depth, retention
from scripts.diagnostics.surface_v3_organic_verify import silhouette
from scripts.diagnostics.surface_v3_representation_verify import evaluator_agreement, read, sha

PROFILE_PATH = ROOT / 'docs/agent/SURFACE_V3_STAGE5K_PROFILE.json'
DECLARATION_CHECKPOINT_PATH = ROOT / 'output/verification/surface-v3-stage5k-20261113-checkpoint/declaration-checkpoint.json'
STAGE5H_FIXTURE = ROOT / 'output/verification/surface-v3-stage5h-fixture-20261112-b'
STAGE5H_FINAL = ROOT / 'output/verification/surface-v3-stage5h-final-20261112-b'
STAGE5J_FIXTURE = ROOT / 'output/verification/surface-v3-stage5j-fixture-20261113-b'
STAGE5J_FINAL = ROOT / 'output/verification/surface-v3-stage5j-final-20261113-b'
STAGE5D_FIXTURE = ROOT / 'output/verification/surface-v3-stage5d-fixture-20261112-a'
STAGE5D_FINAL = ROOT / 'output/verification/surface-v3-stage5d-final-20261112-a'

DEFAULT_FIXTURE = ROOT / 'output/verification/surface-v3-stage5k-fixture-20261113-a'
DEFAULT_OUTPUT = ROOT / 'output/verification/surface-v3-stage5k-final-20261113-a'

CODE_FILES = sorted(set(
    prior_edit.CODE + [
        'genie3d_api/surfaces/analysis_v3.py',
        'genie3d_api/surfaces/atlas_v3.py',
        'genie3d_api/surfaces/authored_subdivision_v3.py',
        'genie3d_api/surfaces/autocorrect.py',
        'genie3d_api/surfaces/detail_atlas_v3.py',
        'genie3d_api/surfaces/document.py',
        'genie3d_api/surfaces/edited_detail_v3.py',
        'genie3d_api/surfaces/fidelity_v3.py',
        'genie3d_api/surfaces/intent.py',
        'genie3d_api/surfaces/organic_v3.py',
        'genie3d_api/surfaces/path_clearance_v3.py',
        'genie3d_api/surfaces/prior_regularized_v3.py',
        'genie3d_api/surfaces/regularized_atlas_v3.py',
        'genie3d_api/surfaces/representation_v3.py',
        'genie3d_api/surfaces/subdivision.py',
        'genie3d_api/surfaces/synchronized_edit_v3.py',
        'genie3d_api/surfaces/validity_v2.py',
        'genie3d_api/materials/observations.py',
        'scripts/diagnostics/surface_v3_real_quality_verify.py',
    ]
))


def atomic_write_bytes(destination: Path, data: bytes) -> None:
    """Write bytes atomically via a same-directory temp file and os.replace."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix='.tmp_', dir=str(destination.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp_path, destination)
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def atomic_write_json(destination: Path, value: object) -> None:
    """Serialize JSON strictly (allow_nan=False) and write atomically."""
    payload = json.dumps(value, indent=2, allow_nan=False).encode('utf-8')
    atomic_write_bytes(destination, payload)


def validate_stage5k_profile(profile: dict) -> None:
    """Validate Stage5k quality profile invariants and RAM policy."""
    if profile.get('schema') != 'genie3d.surface.stage5k.profile.v1' or profile.get('version') != 1:
        raise ValueError('Unsupported Stage5k profile schema/version')
    if profile.get('host_ram_reserve_bytes') != 0:
        raise ValueError('Stage5k requires host_ram_reserve_bytes == 0')
    ram = profile.get('ram_policy', {})
    if (
        ram.get('host_ram_reserve_bytes') != 0
        or ram.get('allow_arbitrary_ram_guard') is not False
        or ram.get('allow_percent_ram_cutoff') is not False
        or ram.get('allow_commit_charge_refusal') is not False
    ):
        raise ValueError('Stage5k RAM policy violation')
    if not profile.get('cohorts', {}).get('full_cohort_denominator_enforced', False):
        raise ValueError('Stage5k requires full_cohort_denominator_enforced == true')


def _require_sha(path: Path, expected_sha: str, label: str) -> str:
    if not path.is_file():
        raise ValueError(f'Missing bound artifact ({label}): {path}')
    actual = sha(path)
    if actual != expected_sha:
        raise ValueError(f'Hash mismatch for {label} ({path}): expected {expected_sha}, got {actual}')
    return actual


def _code_snapshot() -> dict[str, str]:
    return {rel: sha(ROOT / rel) for rel in CODE_FILES}


def _adjacency_average(mesh: trimesh.Trimesh):
    n = len(mesh.vertices)
    edges = np.asarray(mesh.edges_unique, dtype=np.int64)
    rows = np.r_[edges[:, 0], edges[:, 1]]
    cols = np.r_[edges[:, 1], edges[:, 0]]
    adj = coo_matrix((np.ones(len(rows), dtype=np.float64), (rows, cols)), shape=(n, n)).tocsr()
    deg = np.asarray(adj.sum(axis=1)).ravel()
    avg = diags(1.0 / np.maximum(deg, 1.0)) @ adj
    _, labels = connected_components(adj, directed=False)
    return avg, labels


def _cotangent_laplacian_rms(mesh: trimesh.Trimesh, vertex_ids: np.ndarray) -> float:
    """RMS area-normalized cotangent Laplacian ||L_cot(v) / (2 * A_mixed(v))||_2."""
    if not len(vertex_ids):
        return 0.0
    v = np.asarray(mesh.vertices, dtype=np.float64)
    f = np.asarray(mesh.faces, dtype=np.int64)
    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    e0, e1, e2 = p2 - p1, p0 - p2, p1 - p0
    l0_sq = np.sum(e0 * e0, axis=1)
    l1_sq = np.sum(e1 * e1, axis=1)
    l2_sq = np.sum(e2 * e2, axis=1)
    dbl_area = np.maximum(np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1), 1e-30)
    area = 0.5 * dbl_area
    d0 = np.einsum('ij,ij->i', p1 - p0, p2 - p0)
    d1 = np.einsum('ij,ij->i', p2 - p1, p0 - p1)
    d2 = np.einsum('ij,ij->i', p0 - p2, p1 - p2)
    cot0 = np.clip(d0 / dbl_area, -1e6, 1e6)
    cot1 = np.clip(d1 / dbl_area, -1e6, 1e6)
    cot2 = np.clip(d2 / dbl_area, -1e6, 1e6)

    lap = np.zeros_like(v)
    np.add.at(lap, f[:, 1], cot0[:, None] * e0)
    np.add.at(lap, f[:, 2], -cot0[:, None] * e0)
    np.add.at(lap, f[:, 2], cot1[:, None] * e1)
    np.add.at(lap, f[:, 0], -cot1[:, None] * e1)
    np.add.at(lap, f[:, 0], cot2[:, None] * e2)
    np.add.at(lap, f[:, 1], -cot2[:, None] * e2)

    obtuse0, obtuse1, obtuse2 = d0 < 0, d1 < 0, d2 < 0
    obtuse = obtuse0 | obtuse1 | obtuse2
    a0 = np.where(~obtuse, 0.125 * (l2_sq * cot1 + l1_sq * cot2), np.where(obtuse0, 0.5 * area, 0.25 * area))
    a1 = np.where(~obtuse, 0.125 * (l0_sq * cot2 + l2_sq * cot0), np.where(obtuse1, 0.5 * area, 0.25 * area))
    a2 = np.where(~obtuse, 0.125 * (l1_sq * cot0 + l0_sq * cot1), np.where(obtuse2, 0.5 * area, 0.25 * area))
    mixed_area = np.zeros(len(v), dtype=np.float64)
    np.add.at(mixed_area, f[:, 0], np.maximum(a0, 0.0))
    np.add.at(mixed_area, f[:, 1], np.maximum(a1, 0.0))
    np.add.at(mixed_area, f[:, 2], np.maximum(a2, 0.0))

    mag = np.linalg.norm(lap[vertex_ids], axis=1) / np.maximum(2.0 * mixed_area[vertex_ids], 1e-30)
    return float(np.sqrt(np.mean(mag * mag)))


def _quadratic_plane_fit_residual_rms(
    mesh: trimesh.Trimesh,
    labels: np.ndarray,
    vertex_ids: np.ndarray,
    k_neighbors: int = 32,
) -> float:
    """RMS orthogonal distance from each vertex to its local weighted quadratic PCA fit."""
    if not len(vertex_ids):
        return 0.0
    pts = np.asarray(mesh.vertices, dtype=np.float64)
    ext = float(max(mesh.extents))
    res = np.zeros(len(vertex_ids), dtype=np.float64)
    for lbl in np.unique(labels[vertex_ids]):
        members = np.flatnonzero(labels == lbl)
        tree = cKDTree(pts[members])
        sub_idx = np.flatnonzero(labels[vertex_ids] == lbl)
        vids = vertex_ids[sub_idx]
        k = min(k_neighbors, len(members))
        dists, idxs = tree.query(pts[vids], k=k)
        if k == 1:
            dists = dists[:, None]
            idxs = idxs[:, None]
        for pos, (v_id, d, ix) in enumerate(zip(vids, dists, idxs)):
            scale = max(float(d[-1]), ext * 1e-12)
            loc = (pts[members[ix]] - pts[v_id]) / scale
            w = np.exp(-2.0 * (d / scale) ** 2)
            w_sum = float(w.sum())
            if w_sum <= 0 or len(loc) < 6:
                continue
            cen = np.average(loc, axis=0, weights=w)
            cov = (loc - cen).T @ (w[:, None] * (loc - cen)) / w_sum
            _, vecs = np.linalg.eigh(cov)
            x, y, z = loc @ vecs[:, 2], loc @ vecs[:, 1], loc @ vecs[:, 0]
            design = np.column_stack([np.ones(len(x)), x, y, x * x, x * y, y * y])
            sw = np.sqrt(w)
            coeffs, _, rank, _ = np.linalg.lstsq(design * sw[:, None], z * sw, rcond=None)
            if rank == 6:
                res[sub_idx[pos]] = abs(float(coeffs[0])) * scale
    return float(np.sqrt(np.mean(res * res)))


def _edge_dihedrals_deg(mesh: trimesh.Trimesh) -> np.ndarray:
    adj = mesh.face_adjacency
    if not len(adj):
        return np.zeros(0, dtype=np.float64)
    n0 = mesh.face_normals[adj[:, 0]]
    n1 = mesh.face_normals[adj[:, 1]]
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(n0, n1), axis=1), np.einsum('ij,ij->i', n0, n1)))


def compute_mesh_coherence(
    mesh: trimesh.Trimesh,
    cohorts: dict[str, np.ndarray],
    *,
    source_normals: np.ndarray | None = None,
    avg_matrix=None,
    comp_labels: np.ndarray | None = None,
) -> dict[str, dict[str, float]]:
    """Compute local coherence observables over full frozen cohort denominators."""
    if avg_matrix is None or comp_labels is None:
        avg_matrix, comp_labels = _adjacency_average(mesh)
    pts = np.asarray(mesh.vertices, dtype=np.float64)
    lap_vec = avg_matrix @ pts - pts
    own_n = np.asarray(mesh.vertex_normals, dtype=np.float64)
    src_n = own_n if source_normals is None else np.asarray(source_normals, dtype=np.float64)
    nr_own = np.einsum('ij,ij->i', lap_vec, own_n)
    nr_src = np.einsum('ij,ij->i', lap_vec, src_n)
    ul_mag = np.linalg.norm(lap_vec, axis=1)

    out: dict[str, dict[str, float]] = {}
    for label, ids in cohorts.items():
        ids = np.asarray(ids, dtype=np.int64)
        out[label] = {
            'vertex_count': int(len(ids)),
            'normal_residual_rms': float(np.sqrt(np.mean(nr_own[ids] ** 2))) if len(ids) else 0.0,
            'normal_residual_source_normal_rms': float(np.sqrt(np.mean(nr_src[ids] ** 2))) if len(ids) else 0.0,
            'uniform_laplacian_roughness': float(np.sqrt(np.mean(ul_mag[ids] ** 2))) if len(ids) else 0.0,
            'cotangent_laplacian_roughness': _cotangent_laplacian_rms(mesh, ids),
            'quadratic_plane_fit_residual_rms': _quadratic_plane_fit_residual_rms(mesh, comp_labels, ids),
        }
    return out


def compute_dihedral_stability(
    source: trimesh.Trimesh,
    candidate: trimesh.Trimesh,
    cohorts: dict[str, np.ndarray],
    *,
    internal_only: bool = False,
) -> dict[str, dict[str, float | int]]:
    """Compute |theta_cand(e) - theta_src(e)| in degrees over cohort edges."""
    d0 = _edge_dihedrals_deg(source)
    d1 = _edge_dihedrals_deg(candidate)
    dd = np.abs(d1 - d0)
    adj_edges = np.asarray(source.face_adjacency_edges, dtype=np.int64)
    n_verts = len(source.vertices)
    out: dict[str, dict[str, float | int]] = {}
    for label, ids in cohorts.items():
        mask_v = np.zeros(n_verts, dtype=bool)
        mask_v[np.asarray(ids, dtype=np.int64)] = True
        edge_mask = mask_v[adj_edges].all(axis=1) if internal_only else mask_v[adj_edges].any(axis=1)
        vals = dd[edge_mask]
        if not len(vals):
            out[label] = {'edges': 0, 'p50': 0.0, 'p95': 0.0, 'max': 0.0, 'rms': 0.0}
        else:
            out[label] = {
                'edges': int(len(vals)),
                'p50': float(np.percentile(vals, 50)),
                'p95': float(np.percentile(vals, 95)),
                'max': float(vals.max()),
                'rms': float(np.sqrt(np.mean(vals * vals))),
            }
    return out


def compute_displacement_distribution(
    source: trimesh.Trimesh,
    candidate: trimesh.Trimesh,
    cohorts: dict[str, np.ndarray],
) -> dict[str, dict[str, float | int]]:
    """Compute Euclidean displacement summary statistics across full cohorts."""
    disp = np.linalg.norm(np.asarray(candidate.vertices) - np.asarray(source.vertices), axis=1)
    out: dict[str, dict[str, float | int]] = {}
    for label, ids in cohorts.items():
        ids = np.asarray(ids, dtype=np.int64)
        d = disp[ids]
        if not len(d):
            out[label] = {'vertices': 0, 'moved_vertices': 0, 'max': 0.0, 'rms': 0.0, 'p95': 0.0, 'p99': 0.0}
        else:
            out[label] = {
                'vertices': int(len(d)),
                'moved_vertices': int(np.count_nonzero(d > 0.0)),
                'max': float(d.max()),
                'rms': float(np.sqrt(np.mean(d * d))),
                'p95': float(np.percentile(d, 95)),
                'p99': float(np.percentile(d, 99)),
            }
    return out


def float32_roundtrip_floor(mesh: trimesh.Trimesh) -> float:
    """Maximum Euclidean Float32 quantization shift across all mesh vertices."""
    v = np.asarray(mesh.vertices, dtype=np.float64)
    v32 = v.astype(np.float32).astype(np.float64)
    return float(np.linalg.norm(v - v32, axis=1).max())


def evaluate_rest_parent_tolerances(
    before_metrics: dict[str, dict[str, float]],
    after_metrics: dict[str, dict[str, float]],
    dihedral: dict[str, dict[str, float | int]],
    f32_floor: float,
    profile: dict,
) -> dict[str, object]:
    """Evaluate frozen Stage5k rest-parent local coherence and dihedral tolerances."""
    tol = profile['local_coherence_metrics_and_tolerances']['metrics']
    di_tol = tol['dihedral_stability']['tolerance_rest_parent']

    nr_core_before = before_metrics['core']['normal_residual_rms']
    nr_core_after = after_metrics['core']['normal_residual_rms']
    nr_collar_before = before_metrics['collar']['normal_residual_rms']
    nr_collar_after = after_metrics['collar']['normal_residual_rms']
    nr_ok = bool(
        (nr_core_after <= nr_core_before - f32_floor)
        and (nr_collar_after <= nr_collar_before + f32_floor)
    )

    quad_ok = bool(
        all(after_metrics[c]['quadratic_plane_fit_residual_rms'] <= before_metrics[c]['quadratic_plane_fit_residual_rms'] + f32_floor for c in ('core', 'collar', 'eligible'))
    )
    ul_ok = bool(
        all(after_metrics[c]['uniform_laplacian_roughness'] <= before_metrics[c]['uniform_laplacian_roughness'] + f32_floor for c in ('core', 'collar', 'eligible'))
    )
    cot_ok = bool(
        all(after_metrics[c]['cotangent_laplacian_roughness'] <= before_metrics[c]['cotangent_laplacian_roughness'] + f32_floor for c in ('core', 'collar', 'eligible'))
    )
    dihedral_ok = bool(
        dihedral['core']['p95'] <= di_tol['core_p95_delta_degrees_max']
        and dihedral['core']['max'] <= di_tol['core_max_delta_degrees_max']
        and dihedral['collar']['max'] <= di_tol['collar_max_delta_degrees_max']
    )
    passed = bool(nr_ok and quad_ok and ul_ok and cot_ok and dihedral_ok)
    return {
        'passed': passed,
        'normal_residual_passed': nr_ok,
        'quadratic_plane_fit_passed': quad_ok,
        'uniform_laplacian_passed': ul_ok,
        'cotangent_laplacian_passed': cot_ok,
        'dihedral_stability_passed': dihedral_ok,
    }


def classify_outcome(
    *,
    source_valid: bool,
    proposal_reproducible: bool,
    structural_and_path_gates_pass: bool,
    protected_geometry_and_reference_checks_pass: bool,
    local_coherence_and_dihedral_pass: bool,
    fresh_session_persistence_and_export_pass: bool,
    independent_3d_clean_truth_available: bool = False,
    independent_3d_truth_passes: bool = False,
    user_approval_state: str = 'pending_user_review',
    delivered_original_bytes_exact: bool = True,
) -> dict[str, object]:
    """Compute the explicit 7-field Stage5k outcome classification."""
    if user_approval_state not in ('pending_user_review', 'approved', 'rejected'):
        raise ValueError(f'Invalid user_approval_state: {user_approval_state}')
    gates_1_to_4 = bool(
        source_valid
        and proposal_reproducible
        and structural_and_path_gates_pass
        and protected_geometry_and_reference_checks_pass
    )
    if not gates_1_to_4 or not local_coherence_and_dihedral_pass:
        criteria = 'fail'
    elif independent_3d_clean_truth_available:
        criteria = 'pass' if independent_3d_truth_passes else 'fail'
    else:
        criteria = 'review_required_no_independent_3d_truth'

    product_approved = bool(
        criteria == 'pass'
        and user_approval_state == 'approved'
        and fresh_session_persistence_and_export_pass
    )
    real_delivery_activated = product_approved
    if not product_approved and not delivered_original_bytes_exact:
        raise ValueError('Invariant violation: unapproved real delivery must remain byte-exact to original.glb')

    return {
        'source_valid': bool(source_valid),
        'proposal_reproducible': bool(proposal_reproducible),
        'structural_and_path_gates_pass': bool(structural_and_path_gates_pass),
        'protected_geometry_and_reference_checks_pass': bool(protected_geometry_and_reference_checks_pass),
        'declared_real_quality_criteria': criteria,
        'fresh_session_persistence_and_export_pass': bool(fresh_session_persistence_and_export_pass),
        'user_approval_state': user_approval_state,
        'local_coherence_and_dihedral_tolerances_pass': bool(local_coherence_and_dihedral_pass),
        'independent_3d_clean_truth_available': bool(independent_3d_clean_truth_available),
        'product_approved': product_approved,
        'real_delivery_activated': real_delivery_activated,
        'delivered_original_bytes_exact': bool(delivered_original_bytes_exact),
    }


def build_cameras_for_object(obj_name: str, source: trimesh.Trimesh, ref_cam_dict: dict, profile: dict) -> dict[str, MaterialCamera]:
    """Build the 5 frozen Stage5k cameras (reference + front/threequarter/side/top)."""
    cam_cfg = profile['cameras_and_rendering']
    center = np.asarray(cam_cfg['objects'][obj_name]['bounds_center'], dtype=np.float64)
    extent = float(cam_cfg['objects'][obj_name]['extent'])
    if not np.allclose(center, source.bounds.mean(axis=0), atol=1e-12) or abs(extent - float(max(source.extents))) > 1e-12:
        raise ValueError(f'Camera center/extent mismatch for {obj_name}')
    cameras = {'reference': MaterialCamera.from_dict(ref_cam_dict)}
    for view_name, spec in cam_cfg['canonical_view_offsets'].items():
        offset = np.asarray(spec['offset_extent_multiple'], dtype=np.float64) * extent
        cameras[view_name] = look_at_camera(
            center + offset,
            center,
            int(spec['width']),
            int(spec['height']),
            fov=float(spec['fov_degrees']),
            source_id=view_name,
        )
    return cameras


def compute_multiview_silhouettes(
    source32: trimesh.Trimesh,
    candidate32: trimesh.Trimesh,
    cameras: dict[str, MaterialCamera],
    reference_alpha_mask: np.ndarray,
) -> dict[str, dict[str, object]]:
    """Compute reference-view IoU vs input.png and canonical 4-view IoUs vs source."""
    results: dict[str, dict[str, object]] = {}
    all_ref = np.ones(reference_alpha_mask.shape, dtype=bool)
    ref_cam = cameras['reference']
    src_ref = silhouette(source32, ref_cam, reference_alpha_mask, all_ref)['whole']
    cand_ref = silhouette(candidate32, ref_cam, reference_alpha_mask, all_ref)['whole']
    results['reference'] = {
        'source_vs_input_png': src_ref,
        'candidate_vs_input_png': cand_ref,
        'delta_iou': float(cand_ref['iou'] - src_ref['iou']),
        'non_regression_passed': bool(cand_ref['iou'] >= src_ref['iou']),
    }
    for view_name in ('front', 'threequarter', 'side', 'top'):
        cam = cameras[view_name]
        src_fg = render_buffers(source32, cam)[0] > 0
        cand_fg = render_buffers(candidate32, cam)[0] > 0
        inter = int(np.count_nonzero(src_fg & cand_fg))
        union = int(np.count_nonzero(src_fg | cand_fg))
        results[view_name] = {
            'candidate_vs_source_iou': float(inter / max(1, union)),
            'intersection_pixels': inter,
            'union_pixels': union,
            'source_foreground_pixels': int(np.count_nonzero(src_fg)),
            'candidate_foreground_pixels': int(np.count_nonzero(cand_fg)),
        }
    return results


def verify_protected_gates(
    obj_name: str,
    source: trimesh.Trimesh,
    source32: trimesh.Trimesh,
    candidate: trimesh.Trimesh,
    exported: trimesh.Trimesh,
    weights: np.ndarray,
    cameras: dict[str, MaterialCamera],
    ref_buffers_path: Path,
    profile: dict,
    *,
    panda_depths_path: Path | None = None,
    comp_maps_path: Path | None = None,
) -> dict[str, object]:
    """Verify exact locks, export faces, inner shells (panda), unowned depths, and ROIs."""
    locked = weights == 0
    exact_canonical_locks = bool(np.array_equal(candidate.vertices[locked], source.vertices[locked]))
    exact_float32_locks = bool(np.array_equal(exported.vertices[locked], source32.vertices[locked]))
    exact_faces = bool(np.array_equal(exported.faces, source.faces))
    lock_max_disp = float(np.linalg.norm(exported.vertices[locked] - source32.vertices[locked], axis=1).max())

    with np.load(ref_buffers_path, allow_pickle=False) as buf:
        first_faces, first_depth = buf['faces'], buf['depth']
    unowned = first_faces >= 0
    unowned[unowned] = locked[source.faces[first_faces[unowned]]].all(axis=1)
    cand_depth = render_buffers(exported, cameras['reference'])[0]
    unowned_diff = np.abs(cand_depth[unowned] - first_depth[unowned]) if unowned.any() else np.zeros(1)
    unowned_exact = bool(np.array_equal(first_depth[unowned], cand_depth[unowned]))

    inner_shells: list[dict[str, object]] = []
    roi_results: dict[str, dict[str, object]] | None = None
    if obj_name == 'panda':
        if comp_maps_path is None or panda_depths_path is None:
            raise ValueError('Panda protected check requires component-maps.npz and prior-protected-depths.npz')
        expected_shells = profile['protected_rois_and_silhouette']['panda']['inner_negative_volume_cavity_shells']
        with np.load(comp_maps_path, allow_pickle=False) as cm:
            for shell_spec in expected_shells:
                ci = int(shell_spec['component_index'])
                v_ids = cm[f'vertices_{ci}']
                l_faces = cm[f'local_faces_{ci}']
                sub = trimesh.Trimesh(exported.vertices[v_ids].copy(), l_faces, process=False)
                pos_diff = float(np.linalg.norm(exported.vertices[v_ids] - source32.vertices[v_ids], axis=1).max())
                signed_vol = float(sub.volume)
                geom_sha = geometry_hash(sub.vertices, sub.faces)
                inner_shells.append({
                    'component_index': ci,
                    'vertices': int(len(v_ids)),
                    'faces': int(len(l_faces)),
                    'max_pos_diff': pos_diff,
                    'signed_volume': signed_vol,
                    'geometry_sha256': geom_sha,
                    'passed': bool(
                        pos_diff == 0.0
                        and signed_vol < 0.0
                        and geom_sha == shell_spec['geometry_sha256']
                    ),
                })

        roi_cfg = profile['protected_rois_and_silhouette']['panda']
        roi_size = int(roi_cfg['roi_grid_size'])
        extent = float(max(source.extents))
        roi_results = {}
        with np.load(panda_depths_path, allow_pickle=False) as d_npz:
            for roi_name, roi_box in roi_cfg['front_depth_rois'].items():
                ref_d = d_npz[roi_name]
                cur_d = depth(exported, source, roi_box, size=roi_size)
                abs_diff = np.abs(cur_d - ref_d)
                ret = retention(ref_d, cur_d, extent)
                roi_results[roi_name] = {
                    'exact_equal': bool(np.array_equal(ref_d, cur_d)),
                    'max_abs_diff': float(np.nanmax(abs_diff)),
                    'rms_diff': float(np.sqrt(np.nanmean(abs_diff ** 2))),
                    'relief_response': ret['source_aligned_relief_response'],
                }

    passed = bool(
        exact_canonical_locks
        and exact_float32_locks
        and exact_faces
        and lock_max_disp == 0.0
        and unowned_exact
        and all(s['passed'] for s in inner_shells)
        and (roi_results is None or all(r['exact_equal'] for r in roi_results.values()))
    )
    return {
        'passed': passed,
        'exact_canonical_locks': exact_canonical_locks,
        'exact_float32_locks': exact_float32_locks,
        'exact_export_faces': exact_faces,
        'locked_vertices_count': int(np.count_nonzero(locked)),
        'locked_max_displacement': lock_max_disp,
        'unowned_reference_depths_exact': unowned_exact,
        'unowned_reference_max_abs_diff': float(unowned_diff.max()),
        'inner_cavity_shells': inner_shells,
        'front_depth_rois': roi_results,
    }


def _verify_and_freeze_real_case(
    case_name: str,
    obj_name: str,
    out_case: Path,
    profile: dict,
) -> dict[str, object]:
    out_case.mkdir(parents=True, exist_ok=False)
    obj_bind = profile['bindings']['real_objects'][obj_name]
    cohort_cfg = profile['cohorts']['primary'][case_name]
    s5h_fix = STAGE5H_FIXTURE / case_name
    s5h_run = STAGE5H_FINAL / case_name
    s5j_fix = STAGE5J_FIXTURE / case_name
    s5j_run = STAGE5J_FINAL / case_name

    orig_glb = ROOT / obj_bind['original_glb']['path']
    input_png = ROOT / obj_bind['input_png']['path']
    camera_json = ROOT / obj_bind['camera_json']['path']
    intent_json = ROOT / obj_bind['stage2_intent']['path']

    _require_sha(orig_glb, obj_bind['original_glb']['sha256'], f'{obj_name}.original_glb')
    _require_sha(input_png, obj_bind['input_png']['sha256'], f'{obj_name}.input_png')
    _require_sha(camera_json, obj_bind['camera_json']['sha256'], f'{obj_name}.camera_json')

    shutil.copyfile(orig_glb, out_case / 'original.glb')
    shutil.copyfile(input_png, out_case / 'input.png')
    shutil.copyfile(camera_json, out_case / 'camera.json')

    source = load_mesh(orig_glb.read_bytes())
    geom_sha = geometry_hash(source.vertices, source.faces)
    if geom_sha != obj_bind['geometry_sha256']:
        raise ValueError(f'{obj_name} geometry_sha256 mismatch: {geom_sha}')
    if len(source.vertices) != obj_bind['vertices'] or len(source.faces) != obj_bind['faces']:
        raise ValueError(f'{obj_name} vertex/face count mismatch')
    if int(source.body_count) != obj_bind['components'] or int(source.euler_number) != obj_bind['euler']:
        raise ValueError(f'{obj_name} topology mismatch')

    np.savez(out_case / 'input.npz', vertices=source.vertices, faces=source.faces)
    binding = intent.source_reference(source, bytes_sha256=obj_bind['original_glb']['sha256'])
    graph = intent.load(intent_json, source, binding)
    if digest(graph.graph) != obj_bind['stage2_intent']['graph_sha256']:
        raise ValueError(f'{obj_name} Stage2 graph_sha256 mismatch')
    intent.save(out_case / 'graph/intent.json', graph, source, binding)

    for src_file in (
        'annotation.json',
        'binding.json',
        'planning.json',
        'rest.json',
        'engine-profile.json',
        'representation-profile.json',
        'frame.json',
        'reference-buffers.npz',
        'component-maps.npz',
        'inventory.json',
    ):
        shutil.copyfile(s5h_fix / src_file, out_case / src_file)
    if obj_name == 'panda':
        shutil.copyfile(s5h_fix / 'prior-protected-depths.npz', out_case / 'prior-protected-depths.npz')
        shutil.copyfile(s5h_fix / 'prior-profile.json', out_case / 'prior-profile.json')

    for src_file in ('operations.json', 'source-edit-plan.json'):
        shutil.copyfile(s5j_fix / src_file, out_case / src_file)

    for s5h_file, dst_name in (
        ('atlas.json', 'stage5h-atlas.json'),
        ('candidate.npz', 'stage5h-candidate.npz'),
        ('candidate.glb', 'stage5h-candidate.glb'),
        ('delivered.glb', 'stage5h-delivered.glb'),
        ('report.json', 'stage5h-report.json'),
    ):
        if sha(s5h_run / 'delivered.glb') != obj_bind['original_glb']['sha256'] and s5h_file == 'delivered.glb':
            raise ValueError(f'Stage5h delivered.glb for {case_name} is not byte-exact to original.glb')
        shutil.copyfile(s5h_run / s5h_file, out_case / dst_name)

    s5j_edits_dir = out_case / 'stage5j-edits'
    s5j_edits_dir.mkdir()
    for kind in ('identity', 'translate', 'rotate', 'handle'):
        kd = s5j_edits_dir / kind
        kd.mkdir()
        shutil.copyfile(s5j_fix / kind / 'candidate.npz', kd / 'candidate.npz')
        shutil.copyfile(s5j_fix / kind / 'candidate.glb', kd / 'candidate.glb')
        shutil.copyfile(s5j_fix / kind / 'edit.json', kd / 'edit.json')
        shutil.copyfile(s5j_run / kind / 'report.json', kd / 'report.json')

    ann = read(out_case / 'annotation.json')
    pp = read(out_case / 'engine-profile.json')
    layout, eligible_ids = rep._permissions(source, graph, binding, ann, pp, lambda: None)
    weights = layout['weights']
    core_ids = layout['core']
    collar_ids = layout['collar']
    locked_ids = np.flatnonzero(weights == 0)

    proposal = organic_v3.propose(source, graph, binding, ann, pp)
    contact_frozen_ids = np.asarray(proposal.receipt['contact_frozen_vertices'], dtype=np.int64)
    s5h_rep = read(out_case / 'stage5h-report.json')
    uncovered_ids = np.asarray(s5h_rep['fit']['uncovered_vertices'], dtype=np.int64)
    unsupported_count = int(proposal.receipt['solver']['unsupported_vertices'])

    expected_counts = cohort_cfg['counts']
    actual_counts = {
        'total_mesh_vertices': int(len(source.vertices)),
        'allowed_vertices': int(len(ann['allowed_vertices'])),
        'zero_weight_locked_vertices': int(len(locked_ids)),
        'eligible_vertices': int(len(eligible_ids)),
        'core_vertices': int(len(core_ids)),
        'collar_vertices': int(len(collar_ids)),
        'contact_frozen_vertices': int(len(contact_frozen_ids)),
        'atlas_uncovered_vertices': int(len(uncovered_ids)),
        'solver_unsupported_vertices': unsupported_count,
        'target_moved_vertices': int(len(proposal.receipt['moved_vertices'])),
    }
    for key, val in actual_counts.items():
        if val != expected_counts[key]:
            raise ValueError(f'{case_name} cohort count mismatch for {key}: expected {expected_counts[key]}, got {val}')

    np.savez(
        out_case / 'cohorts.npz',
        eligible=eligible_ids,
        core=core_ids,
        collar=collar_ids,
        locked=locked_ids,
        allowed=np.asarray(ann['allowed_vertices'], dtype=np.int64),
        contact_frozen=contact_frozen_ids,
        atlas_uncovered=uncovered_ids,
        weights=weights,
    )

    cameras = build_cameras_for_object(obj_name, source, read(out_case / 'camera.json'), profile)
    atomic_write_json(out_case / 'cameras.json', {k: c.to_dict() for k, c in cameras.items()})
    return {
        'case': case_name,
        'object': obj_name,
        'counts': actual_counts,
        'stage5h_candidate_sha256': s5h_rep['candidate_sha256'],
        'organic_target_sha256': proposal.receipt['candidate_sha256'],
    }


def _freeze_secondary_case(case_name: str, obj_name: str, out_case: Path, profile: dict) -> dict[str, object]:
    out_case.mkdir(parents=True, exist_ok=False)
    obj_bind = profile['bindings']['real_objects'][obj_name]
    cohort_cfg = profile['cohorts']['secondary_reference_comparison'][case_name]
    orig_glb = ROOT / obj_bind['original_glb']['path']
    intent_json = ROOT / obj_bind['stage2_intent']['path']
    s5d_run = STAGE5D_FINAL / case_name

    shutil.copyfile(orig_glb, out_case / 'original.glb')
    source = load_mesh(orig_glb.read_bytes())
    np.savez(out_case / 'input.npz', vertices=source.vertices, faces=source.faces)
    binding = intent.source_reference(source, bytes_sha256=obj_bind['original_glb']['sha256'])
    graph = intent.load(intent_json, source, binding)
    intent.save(out_case / 'graph/intent.json', graph, source, binding)

    shutil.copyfile(s5d_run / 'annotation.json', out_case / 'annotation.json')
    shutil.copyfile(STAGE5D_FIXTURE / 'engine-profile.json', out_case / 'engine-profile.json')
    for f in ('candidate.glb', 'candidate.npz', 'target.npz', 'report.json'):
        shutil.copyfile(s5d_run / f, out_case / f'stage5d-{f}')

    ann = read(out_case / 'annotation.json')
    pp = read(out_case / 'engine-profile.json')
    layout, eligible_ids = rep._permissions(source, graph, binding, ann, pp, lambda: None)
    counts = cohort_cfg['counts']
    if (
        len(ann['allowed_vertices']) != counts['allowed_vertices']
        or len(eligible_ids) != counts['eligible_vertices']
        or len(layout['core']) != counts['core_vertices']
        or len(layout['collar']) != counts['collar_vertices']
    ):
        raise ValueError(f'Secondary cohort count mismatch for {case_name}')

    np.savez(
        out_case / 'cohorts.npz',
        eligible=eligible_ids,
        core=layout['core'],
        collar=layout['collar'],
        locked=np.flatnonzero(layout['weights'] == 0),
        weights=layout['weights'],
    )
    return {'case': case_name, 'object': obj_name, 'counts': counts}


def freeze(output: Path) -> None:
    """Freeze and hash-verify all Stage5k profiles, priors, real assets, and controls."""
    profile = read(PROFILE_PATH)
    validate_stage5k_profile(profile)
    checkpoint = read(DECLARATION_CHECKPOINT_PATH)
    if checkpoint.get('host_ram_reserve_bytes') != 0:
        raise ValueError('Declaration checkpoint violates host_ram_reserve_bytes == 0')

    owned = checkpoint['owned_declaration_files']
    _require_sha(PROFILE_PATH, owned['docs/agent/SURFACE_V3_STAGE5K_PROFILE.json']['sha256'], 'profile')
    _require_sha(ROOT / profile['provenance_doc'], owned['docs/antigravity/geometry-autocorrect/10_STAGE5K_REFERENCE_PROVENANCE.md']['sha256'], 'provenance_doc')

    native_cfg = profile['bindings']['native_binary']
    native_sha = _require_sha(ROOT / native_cfg['path'], native_cfg['sha256'], 'genie-subdivision.exe')

    prior_profiles_sha: dict[str, str] = {}
    for key, spec in profile['bindings']['prior_profiles'].items():
        prior_profiles_sha[key] = _require_sha(ROOT / spec['path'], spec['sha256'], f'prior_profile.{key}')

    prior_evidence_sha: dict[str, str] = {}
    for key, spec in profile['bindings']['prior_evidence'].items():
        prior_evidence_sha[key] = _require_sha(ROOT / spec['path'], spec['sha256'], f'prior_evidence.{key}')

    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(PROFILE_PATH, output / 'profile.json')
    shutil.copyfile(DECLARATION_CHECKPOINT_PATH, output / 'declaration-checkpoint.json')
    for name, src in (
        ('detail-profile.json', STAGE5H_FIXTURE / 'detail-profile.json'),
        ('authoring-profile.json', STAGE5H_FIXTURE / 'authoring-profile.json'),
        ('representation-profile.json', STAGE5H_FIXTURE / 'representation-profile.json'),
        ('projection-profile.json', STAGE5H_FIXTURE / 'projection-profile.json'),
        ('atlas-profile.json', STAGE5H_FIXTURE / 'profile.json'),
        ('edit-profile.json', STAGE5J_FIXTURE / 'edit-profile.json'),
        ('clearance-profile.json', STAGE5J_FIXTURE / 'clearance-profile.json'),
    ):
        shutil.copyfile(src, output / name)

    primary_info = {
        'panda-body': _verify_and_freeze_real_case('panda-body', 'panda', output / 'panda-body', profile),
        'car-hood': _verify_and_freeze_real_case('car-hood', 'car', output / 'car-hood', profile),
    }
    secondary_info = {
        'panda-central-belly': _freeze_secondary_case('panda-central-belly', 'panda', output / 'secondary/panda-central-belly', profile),
        'car-central-hood': _freeze_secondary_case('car-central-hood', 'car', output / 'secondary/car-central-hood', profile),
    }

    invalid_info = []
    for ctrl in profile['controls']['retained_invalid_source_controls']:
        seed = int(ctrl['seed'])
        cdir = output / 'controls' / f'invalid-{seed}'
        cdir.mkdir(parents=True)
        in_glb = ROOT / ctrl['input_glb']
        in_npz = ROOT / ctrl['input_npz']
        rep_json = ROOT / ctrl['report']
        _require_sha(in_glb, ctrl['input_glb_sha256'], f'control-{seed}.input.glb')
        _require_sha(in_npz, ctrl['input_npz_sha256'], f'control-{seed}.input.npz')
        _require_sha(rep_json, ctrl['report_sha256'], f'control-{seed}.report.json')
        rep_data = read(rep_json)
        if (
            rep_data.get('source_sha256') != ctrl['source_geometry_sha256']
            or rep_data.get('choice') != ctrl['expected_choice']
            or rep_data.get('validation', {}).get('structurally_qualified') is not False
        ):
            raise ValueError(f'Retained invalid control {seed} metadata mismatch')
        shutil.copyfile(in_glb, cdir / 'input.glb')
        shutil.copyfile(in_npz, cdir / 'input.npz')
        shutil.copyfile(rep_json, cdir / 'report.json')
        invalid_info.append({'seed': seed, 'source_geometry_sha256': ctrl['source_geometry_sha256']})

    code_sha = _code_snapshot()
    assets_sha = {p.relative_to(output).as_posix(): sha(p) for p in output.rglob('*') if p.is_file()}
    manifest = {
        'schema': 'genie.stage5k.real-quality-fixture',
        'version': 1,
        'host_ram_reserve_bytes': 0,
        'profile_sha256': sha(PROFILE_PATH),
        'provenance_doc_sha256': sha(ROOT / profile['provenance_doc']),
        'declaration_checkpoint_sha256': sha(DECLARATION_CHECKPOINT_PATH),
        'native_sha256': native_sha,
        'prior_profiles_sha256': prior_profiles_sha,
        'prior_evidence_sha256': prior_evidence_sha,
        'primary_cases': primary_info,
        'secondary_cases': secondary_info,
        'retained_invalid_controls': invalid_info,
        'code_sha256': code_sha,
        'assets_sha256': assets_sha,
    }
    atomic_write_json(output / 'fixture.json', manifest)
    print(json.dumps({'status': 'frozen', 'fixture_sha256': sha(output / 'fixture.json'), 'assets': len(assets_sha)}), flush=True)


def load_fixture(folder: Path) -> dict:
    """Verify frozen Stage5k fixture assets, code, native evaluator, and profile hashes."""
    manifest = read(folder / 'fixture.json')
    if manifest.get('schema') != 'genie.stage5k.real-quality-fixture' or manifest.get('version') != 1:
        raise ValueError('Unsupported Stage5k fixture schema/version')
    if manifest.get('host_ram_reserve_bytes') != 0:
        raise ValueError('Fixture violates host_ram_reserve_bytes == 0')
    profile = read(folder / 'profile.json')
    validate_stage5k_profile(profile)
    if sha(folder / 'profile.json') != manifest['profile_sha256']:
        raise ValueError('Frozen Stage5k profile changed')
    for rel, expected in manifest['assets_sha256'].items():
        if sha(folder / rel) != expected:
            raise ValueError(f'Frozen Stage5k asset changed: {rel}')
    for rel, expected in manifest['code_sha256'].items():
        if sha(ROOT / rel) != expected:
            raise ValueError(f'Frozen Stage5k code changed: {rel}')
    if sha(edit.NATIVE) != manifest['native_sha256']:
        raise ValueError('Frozen native evaluator changed')
    return manifest


def _audit_mesh_pair(source: trimesh.Trimesh, candidate: trimesh.Trimesh, root: Path) -> dict[str, dict]:
    source32 = trimesh.Trimesh(source.vertices.astype(np.float32).astype(np.float64), source.faces, process=False)
    cand32 = trimesh.Trimesh(candidate.vertices.astype(np.float32).astype(np.float64), candidate.faces, process=False)
    return {
        'source': audit_mesh(source, root / 'source'),
        'source_float32': audit_mesh(source32, root / 'source_float32'),
        'candidate': audit_mesh(candidate, root / 'candidate'),
        'candidate_float32': audit_mesh(cand32, root / 'candidate_float32'),
    }


def _evaluate_rest_parent(
    case_name: str,
    obj_name: str,
    fix_dir: Path,
    out_dir: Path,
    profile: dict,
    clearance_profile: dict,
) -> tuple[dict, dict, trimesh.Trimesh, dict[str, np.ndarray]]:
    """Reproduce and evaluate Stage5h rest-detail parent vs original.glb."""
    out_dir.mkdir(parents=True)
    print(f'rest-parent {case_name}', flush=True)

    orig_glb = fix_dir / 'original.glb'
    source = load_mesh(orig_glb.read_bytes())
    source32 = trimesh.Trimesh(source.vertices.astype(np.float32).astype(np.float64), source.faces, process=False)
    binding = read(fix_dir / 'binding.json')
    graph = intent.load(fix_dir / 'graph/intent.json', source, binding)
    ann = read(fix_dir / 'annotation.json')
    pp = read(fix_dir / 'engine-profile.json')
    rest = read(fix_dir / 'rest.json')

    parent_value, parent_mesh, fit_report = detail.author(rest, source, graph, binding, out_dir / 'author')
    detail.save(out_dir / 'atlas.json', parent_value, source, graph, binding)
    loaded_parent = detail.load(out_dir / 'atlas.json', source, graph, binding)
    restored_parent, replay_report = detail.restore(loaded_parent, source, graph, binding, out_dir / 'restore')

    organic_prop = organic_v3.propose(source, graph, binding, ann, pp)
    organic_vs_parent_max = float(np.linalg.norm(parent_mesh.vertices - organic_prop.mesh.vertices, axis=1).max())
    restore_exact = bool(np.array_equal(restored_parent.vertices, parent_mesh.vertices))
    reproducible = bool(
        parent_value['result_sha256'] == read(fix_dir / 'stage5h-report.json')['candidate_sha256']
        and restore_exact
        and fit_report.get('target_sha256') == organic_prop.receipt['candidate_sha256']
        and bool(fit_report.get('passed'))
    )

    np.savez(out_dir / 'candidate.npz', vertices=parent_mesh.vertices, faces=parent_mesh.faces)
    parent_mesh.export(out_dir / 'candidate.glb')
    exported = load_mesh((out_dir / 'candidate.glb').read_bytes())
    shutil.copyfile(orig_glb, out_dir / 'delivered.glb')
    delivered_exact = sha(out_dir / 'delivered.glb') == sha(orig_glb)

    audits = _audit_mesh_pair(source, parent_mesh, out_dir / 'audits')
    source_valid = bool(
        audits['source']['no_detected_defects']
        and audits['source_float32']['no_detected_defects']
        and source.is_volume
        and source32.is_volume
    )
    clearance = path.both(source, parent_mesh, clearance_profile)
    cand32 = trimesh.Trimesh(parent_mesh.vertices.astype(np.float32).astype(np.float64), parent_mesh.faces, process=False)
    orient_c = organic_v3.orientation_path(source, parent_mesh)
    orient_f32 = organic_v3.orientation_path(source32, cand32)
    topo_ok = bool(
        all(m.is_volume and m.body_count == source.body_count and m.euler_number == source.euler_number for m in (source, source32, parent_mesh, cand32, exported))
    )
    inconclusive_pairs = sum(int(r['legacy']['inconclusive_pairs']) for r in clearance['receipts'].values())
    unproven_pairs = sum(
        sum(1 for p in r['pairs'] if not p['passed'])
        for r in clearance['receipts'].values()
    )
    structural_ok = bool(
        all(a['no_detected_defects'] for a in audits.values())
        and topo_ok
        and orient_c['passed']
        and orient_f32['passed']
        and clearance['passed']
        and unproven_pairs == 0
    )

    with np.load(fix_dir / 'cohorts.npz', allow_pickle=False) as c_npz:
        cohorts = {k: c_npz[k] for k in ('core', 'collar', 'eligible')}
        weights = c_npz['weights']

    cameras = build_cameras_for_object(obj_name, source, read(fix_dir / 'camera.json'), profile)
    ref_alpha = np.asarray(Image.open(fix_dir / 'input.png').convert('RGBA'))[:, :, 3] > 127
    protection = verify_protected_gates(
        obj_name,
        source,
        source32,
        parent_mesh,
        exported,
        weights,
        cameras,
        fix_dir / 'reference-buffers.npz',
        profile,
        panda_depths_path=(fix_dir / 'prior-protected-depths.npz') if obj_name == 'panda' else None,
        comp_maps_path=(fix_dir / 'component-maps.npz') if obj_name == 'panda' else None,
    )
    silhouettes = compute_multiview_silhouettes(source32, exported, cameras, ref_alpha)
    protected_ok = bool(protection['passed'] and silhouettes['reference']['non_regression_passed'])

    avg_mat, comp_labels = _adjacency_average(source)
    before_metrics = compute_mesh_coherence(source32, cohorts, source_normals=source32.vertex_normals, avg_matrix=avg_mat, comp_labels=comp_labels)
    after_metrics = compute_mesh_coherence(exported, cohorts, source_normals=source32.vertex_normals, avg_matrix=avg_mat, comp_labels=comp_labels)
    dihedral = compute_dihedral_stability(source32, exported, cohorts)
    displacements = compute_displacement_distribution(source32, exported, cohorts)
    src_f32_floor = float32_roundtrip_floor(source)
    cand_f32_floor = float32_roundtrip_floor(parent_mesh)
    tolerances = evaluate_rest_parent_tolerances(before_metrics, after_metrics, dihedral, cand_f32_floor, profile)

    export_roundtrip_exact = bool(np.array_equal(exported.vertices, cand32.vertices))
    outcome = classify_outcome(
        source_valid=source_valid,
        proposal_reproducible=reproducible,
        structural_and_path_gates_pass=structural_ok,
        protected_geometry_and_reference_checks_pass=protected_ok,
        local_coherence_and_dihedral_pass=tolerances['passed'],
        fresh_session_persistence_and_export_pass=bool(restore_exact and export_roundtrip_exact),
        independent_3d_clean_truth_available=False,
        delivered_original_bytes_exact=delivered_exact,
    )

    report = {
        'case': case_name,
        'object': obj_name,
        'candidate_sha256': parent_value['result_sha256'],
        'organic_target_sha256': organic_prop.receipt['candidate_sha256'],
        'organic_vs_parent_max_diff': organic_vs_parent_max,
        'fit_report': fit_report,
        'replay_report': replay_report,
        'audits': audits,
        'topology_preserved': topo_ok,
        'orientation_canonical': orient_c,
        'orientation_float32': orient_f32,
        'clearance': {
            'passed': clearance['passed'],
            'proofs': clearance['proofs'],
            'legacy_inconclusive_pairs_total': inconclusive_pairs,
            'unproven_pairs': unproven_pairs,
        },
        'float32_roundtrip_floor': {
            'source': src_f32_floor,
            'candidate': cand_f32_floor,
        },
        'cohorts_denominators': {k: int(len(v)) for k, v in cohorts.items()},
        'coherence_before': before_metrics,
        'coherence_after_float32': after_metrics,
        'dihedral_stability': dihedral,
        'displacement_distribution': displacements,
        'tolerances': tolerances,
        'protection': protection,
        'silhouettes': silhouettes,
        'export_float32_exact': export_roundtrip_exact,
        'delivered_original_bytes_exact': delivered_exact,
        'outcome_classification': outcome,
    }
    atomic_write_json(out_dir / 'report.json', report)
    print(json.dumps({
        'rest_parent': case_name,
        'criteria': outcome['declared_real_quality_criteria'],
        'dihedral_core_max': dihedral['core']['max'],
        'cot_core_before': before_metrics['core']['cotangent_laplacian_roughness'],
        'cot_core_after': after_metrics['core']['cotangent_laplacian_roughness'],
    }), flush=True)
    return report, parent_value, parent_mesh, cohorts


def _transport_inverse(mesh: trimesh.Trimesh, operation: dict) -> tuple[trimesh.Trimesh, np.ndarray]:
    """Return mesh inverse-transformed to rest frame and its 4x4 inverse rigid matrix."""
    pts = np.asarray(mesh.vertices, dtype=np.float64).copy()
    mat = np.eye(4, dtype=np.float64)
    kind = operation['kind']
    if kind == 'translate':
        vec = np.asarray(operation['vector'], dtype=np.float64)
        pts -= vec
        mat[:3, 3] = -vec
    elif kind == 'rotate':
        r = edit.rotation(operation['axis'], operation['angle'])
        pivot = np.asarray(operation['pivot'], dtype=np.float64)
        pts = (pts - pivot) @ r + pivot
        mat[:3, :3] = r.T
        mat[:3, 3] = pivot - r.T @ pivot
    return trimesh.Trimesh(pts, mesh.faces.copy(), process=False), mat


def _evaluate_edits(
    case_name: str,
    obj_name: str,
    fix_dir: Path,
    out_dir: Path,
    parent_value: dict,
    parent_mesh: trimesh.Trimesh,
    rest_report: dict,
    cohorts: dict[str, np.ndarray],
    profile: dict,
    edit_profile: dict,
    clearance_profile: dict,
) -> dict[str, object]:
    """Reproduce and evaluate the 4 bounded single-edit operations + fresh persistence."""
    edits_root = out_dir / 'edits'
    edits_root.mkdir(parents=True)
    orig_glb = fix_dir / 'original.glb'
    source = load_mesh(orig_glb.read_bytes())
    source32 = trimesh.Trimesh(source.vertices.astype(np.float32).astype(np.float64), source.faces, process=False)
    binding = read(fix_dir / 'binding.json')
    graph = intent.load(fix_dir / 'graph/intent.json', source, binding)
    with np.load(fix_dir / 'cohorts.npz', allow_pickle=False) as c_npz:
        weights = c_npz['weights']
    cameras = build_cameras_for_object(obj_name, source, read(fix_dir / 'camera.json'), profile)
    ref_alpha = np.asarray(Image.open(fix_dir / 'input.png').convert('RGBA'))[:, :, 3] > 127
    avg_mat, comp_labels = _adjacency_average(source)
    parent32 = trimesh.Trimesh(parent_mesh.vertices.astype(np.float32).astype(np.float64), parent_mesh.faces, process=False)

    operations = read(fix_dir / 'operations.json')
    edit_reports = []
    identity_value = None
    negatives = []

    with edit.Session(parent_value, source, graph, binding, edit_profile, out_dir / 'session') as session:
        tokens = {'expected_parent_sha256': session.parent_sha256, 'expected_revision': 0}
        for op in operations:
            kind = op['kind']
            edir = edits_root / kind
            edir.mkdir()
            print(f'edit {case_name} {kind}', flush=True)
            t0 = time.monotonic()

            val, cand, fit = session.author(op, edir / 'author', **tokens)
            session.save(edir / 'edit.json', val, **tokens)
            np.savez(edir / 'candidate.npz', vertices=cand.vertices, faces=cand.faces)
            cand.export(edir / 'candidate.glb')
            exported = load_mesh((edir / 'candidate.glb').read_bytes())
            shutil.copyfile(orig_glb, edir / 'delivered.glb')
            delivered_exact = sha(edir / 'delivered.glb') == sha(orig_glb)

            expected_oracle, active = prior_edit.oracle(source, parent_mesh, parent_value, session.root, edir / 'author', op, weights)
            canonical_oracle_max = float(np.linalg.norm(expected_oracle.vertices - cand.vertices, axis=1).max())
            affine_max = None
            if kind in ('identity', 'translate', 'rotate'):
                affine_pts = prior_edit.affine_oracle(source, parent_mesh, op, weights, active)
                affine_max = float(np.linalg.norm(affine_pts - cand.vertices, axis=1).max())
            oracle_ok = bool(
                canonical_oracle_max <= float(max(source.extents)) * 1e-12
                and (affine_max is None or affine_max <= float(max(source.extents)) * 1e-12)
            )

            s5j_rep = read(fix_dir / 'stage5j-edits' / kind / 'report.json')
            if kind == 'identity':
                identity_value = val
                repro_ok = bool(
                    np.array_equal(cand.vertices, parent_mesh.vertices)
                    and val['result_sha256'] == parent_value['result_sha256']
                )
                validation = {
                    'structurally_qualified': bool(repro_ok and oracle_ok),
                    'clearance': {'passed': True, 'reused_from_parent': True, 'proofs': rest_report['clearance']['proofs']},
                    'audits': rest_report['audits'],
                }
                eval_check = {}
            else:
                validation = sync.qualify(session, val, cand, edir / 'validation', clearance_profile=clearance_profile, **tokens)
                selected = [val['charts'][0], val['charts'][-1]] if kind == 'rotate' else (
                    [next(p for p in val['charts'] if p['id'] == op['chart_id'])] if kind == 'handle' else []
                )
                eval_check = {}
                for patch in selected:
                    edest = edir / f'evaluator-{patch["id"]}'
                    edest.mkdir()
                    eval_check[patch['id']] = evaluator_agreement(patch['surface'], edest)
                repro_ok = True
                if 'candidate_sha256' in s5j_rep:
                    repro_ok = bool(val['result_sha256'] == s5j_rep['candidate_sha256'])
                elif (fix_dir / 'stage5j-edits' / kind / 'candidate.npz').exists():
                    s5j_cand = family.load_npz(fix_dir / 'stage5j-edits' / kind / 'candidate.npz')
                    repro_ok = bool(val['result_sha256'] == geometry_hash(s5j_cand.vertices, s5j_cand.faces))

            protection = verify_protected_gates(
                obj_name,
                source,
                source32,
                cand,
                exported,
                weights,
                cameras,
                fix_dir / 'reference-buffers.npz',
                profile,
                panda_depths_path=(fix_dir / 'prior-protected-depths.npz') if obj_name == 'panda' else None,
                comp_maps_path=(fix_dir / 'component-maps.npz') if obj_name == 'panda' else None,
            )

            transport_check: dict[str, object]
            if kind == 'identity':
                max_canon = float(np.linalg.norm(cand.vertices - parent_mesh.vertices, axis=1).max())
                max_f32 = float(np.linalg.norm(exported.vertices - parent32.vertices, axis=1).max())
                transport_check = {
                    'kind': 'identity',
                    'max_canonical_diff_vs_parent': max_canon,
                    'max_float32_diff_vs_parent': max_f32,
                    'passed': bool(max_canon == 0.0 and max_f32 == 0.0),
                }
            elif kind in ('translate', 'rotate'):
                cand_inv, t_inv = _transport_inverse(exported, op)
                core_only = {'core': cohorts['core']}
                inv_metrics = compute_mesh_coherence(cand_inv, core_only, avg_matrix=avg_mat, comp_labels=comp_labels)['core']
                rest_core = rest_report['coherence_after_float32']['core']
                tol_bound = float(max(source.extents)) * 1e-6 + float(rest_report['float32_roundtrip_floor']['candidate'])
                metric_diffs = {
                    m: abs(inv_metrics[m] - rest_core[m])
                    for m in ('normal_residual_rms', 'quadratic_plane_fit_residual_rms', 'uniform_laplacian_roughness', 'cotangent_laplacian_roughness')
                }
                di_vs_parent = compute_dihedral_stability(parent32, cand_inv, {'core': cohorts['core']}, internal_only=True)['core']

                ref_cam = cameras['reference']
                transported_cam = MaterialCamera(
                    ref_cam.intrinsics.copy(),
                    ref_cam.world_to_camera @ np.linalg.inv(t_inv),
                    ref_cam.width,
                    ref_cam.height,
                    'transported_reference',
                    'transported',
                ).validate()
                t_sil = silhouette(exported, transported_cam, ref_alpha, np.ones(ref_alpha.shape, dtype=bool))['whole']
                src_sil = rest_report['silhouettes']['reference']['source_vs_input_png']
                transport_check = {
                    'kind': kind,
                    'transported_core_metrics': inv_metrics,
                    'metric_diffs_vs_rest_parent_core': metric_diffs,
                    'tolerance_bound': tol_bound,
                    'dihedral_core_internal_vs_parent': di_vs_parent,
                    'transported_silhouette_vs_input_png': t_sil,
                    'passed': bool(
                        all(d <= tol_bound for d in metric_diffs.values())
                        and di_vs_parent['max'] <= 1e-3
                        and t_sil['iou'] >= src_sil['iou'] - 1e-4
                    ),
                }
            else:
                disp_vs_parent = compute_displacement_distribution(parent32, exported, cohorts)
                di_vs_parent = compute_dihedral_stability(parent32, exported, cohorts)
                handle_sil = compute_multiview_silhouettes(source32, exported, cameras, ref_alpha)
                transport_check = {
                    'kind': 'handle',
                    'displacement_vs_rest_parent': disp_vs_parent,
                    'dihedral_vs_rest_parent': di_vs_parent,
                    'silhouettes': handle_sil,
                    'bounded_movement_ok': bool(fit['passed'] and fit['visible_edit_extent_fraction'] >= edit_profile['minimum_visible_edit_extent_fraction']),
                    'passed': bool(fit['passed'] and protection['passed'] and handle_sil['reference']['non_regression_passed']),
                }

            eval_ok = all(e['passed'] for g in eval_check.values() for e in g.values())
            unproven = 0
            if kind != 'identity':
                unproven = sum(sum(1 for p in r['pairs'] if not p['passed']) for r in validation['clearance']['receipts'].values())
            struct_ok = bool(
                validation['structurally_qualified']
                and oracle_ok
                and eval_ok
                and unproven == 0
            )
            erow = {
                'kind': kind,
                'candidate_sha256': val['result_sha256'],
                'proposal_reproducible': repro_ok,
                'structurally_qualified': struct_ok,
                'oracle': {'canonical_maximum': canonical_oracle_max, 'affine_maximum': affine_max, 'passed': oracle_ok},
                'fit': fit,
                'validation_summary': {
                    'structurally_qualified': validation['structurally_qualified'],
                    'clearance_passed': validation['clearance']['passed'],
                    'clearance_proofs': validation['clearance'].get('proofs'),
                    'unproven_pairs': unproven,
                },
                'evaluator': eval_check,
                'protection': protection,
                'transport_invariance': transport_check,
                'delivered_original_bytes_exact': delivered_exact,
                'seconds': time.monotonic() - t0,
            }
            atomic_write_json(edir / 'report.json', erow)
            edit_reports.append(erow)
            print(json.dumps({'edit_done': case_name, 'kind': kind, 'structural': struct_ok, 'transport_ok': transport_check['passed'], 'seconds': erow['seconds']}), flush=True)

        if case_name == 'panda-body' and identity_value is not None:
            neg_specs = profile['controls']['stale_token_and_tamper_session_negatives']
            neg_root = out_dir / 'negatives'
            neg_root.mkdir()
            for spec in neg_specs:
                n_name = spec['name']
                expected_sub = spec['expected_reason_substring']
                value_copy = deepcopy(identity_value)
                toks = {'expected_parent_sha256': session.parent_sha256, 'expected_revision': 0}
                if n_name == 'parent-token':
                    toks['expected_parent_sha256'] = '0' * 64
                elif n_name == 'revision-token':
                    toks['expected_revision'] = 1
                elif n_name == 'parent-rehash':
                    value_copy['parent']['detail_receipt']['candidate_sha256'] = '0' * 64
                    value_copy['parent_sha256'] = digest(value_copy['parent'])
                elif n_name == 'revision':
                    value_copy['revision'] = 2
                elif n_name == 'cage':
                    value_copy['charts'][0]['surface']['points'][0][0] += 1e-6
                elif n_name == 'transport':
                    value_copy['charts'][0]['receipt']['transport_sha256'] = '0' * 64
                elif n_name == 'result':
                    value_copy['result_sha256'] = '0' * 64
                elif n_name == 'profile':
                    value_copy['profile']['maximum_frame_rotation_radians'] *= 2.0
                else:
                    raise ValueError(f'Unknown negative spec: {n_name}')
                ndir = neg_root / n_name
                ndir.mkdir()
                reason = None
                try:
                    session.restore(value_copy, ndir / 'replay', **toks)
                except ValueError as err:
                    reason = str(err)
                shutil.copyfile(orig_glb, ndir / 'delivered.glb')
                nrow = {
                    'name': n_name,
                    'expected_reason_substring': expected_sub,
                    'actual_reason': reason,
                    'passed': bool(reason is not None and expected_sub in reason),
                    'delivered_original_bytes_exact': sha(ndir / 'delivered.glb') == sha(orig_glb),
                }
                atomic_write_json(ndir / 'report.json', nrow)
                negatives.append(nrow)

    session_closed = bool(session.closed and not session._charts and session._base_mesh is None)

    # Fresh Session save/load/restore persistence & .close()
    fresh_dir = out_dir / 'fresh_session'
    fresh_dir.mkdir()
    with edit.Session(parent_value, source, graph, binding, edit_profile, fresh_dir / 'session') as fresh:
        toks = {'expected_parent_sha256': fresh.parent_sha256, 'expected_revision': 0}
        loaded_edit = fresh.load(edits_root / 'handle/edit.json', **toks)
        restored_handle, _ = fresh.restore(loaded_edit, fresh_dir / 'replay', **toks)
        saved_handle = family.load_npz(edits_root / 'handle/candidate.npz')
        fresh_exact = bool(np.array_equal(restored_handle.vertices, saved_handle.vertices))
    fresh_closed = bool(fresh.closed and not fresh._charts and fresh._base_mesh is None)
    closed_rejects = False
    try:
        fresh.restore(loaded_edit, fresh_dir / 'after_close', **toks)
    except ValueError:
        closed_rejects = True

    return {
        'edits': edit_reports,
        'all_edits_structurally_qualified': bool(all(e['structurally_qualified'] for e in edit_reports)),
        'all_edits_reproducible': bool(all(e['proposal_reproducible'] for e in edit_reports)),
        'all_edits_delivered_original_bytes_exact': bool(all(e['delivered_original_bytes_exact'] for e in edit_reports)),
        'session_closed': session_closed,
        'fresh_session_persistence': {
            'exact_restore': fresh_exact,
            'closed_cleanly': fresh_closed,
            'rejects_after_close': closed_rejects,
            'passed': bool(fresh_exact and fresh_closed and closed_rejects),
        },
        'stale_token_and_tamper_negatives': negatives,
    }


def _evaluate_secondary_case(case_name: str, obj_name: str, fix_dir: Path, out_dir: Path) -> dict[str, object]:
    out_dir.mkdir(parents=True)
    orig_glb = fix_dir / 'original.glb'
    source = load_mesh(orig_glb.read_bytes())
    source32 = trimesh.Trimesh(source.vertices.astype(np.float32).astype(np.float64), source.faces, process=False)
    binding = intent.source_reference(source, bytes_sha256=sha(orig_glb))
    graph = intent.load(fix_dir / 'graph/intent.json', source, binding)
    ann = read(fix_dir / 'annotation.json')
    pp = read(fix_dir / 'engine-profile.json')

    proposal = organic_v3.propose(source, graph, binding, ann, pp)
    np.savez(out_dir / 'organic_target.npz', vertices=proposal.mesh.vertices, faces=proposal.mesh.faces)
    proposal.mesh.export(out_dir / 'organic_target.glb')
    target32 = load_mesh((out_dir / 'organic_target.glb').read_bytes())
    s5d_cand32 = load_mesh((fix_dir / 'stage5d-candidate.glb').read_bytes())
    shutil.copyfile(orig_glb, out_dir / 'delivered.glb')

    with np.load(fix_dir / 'cohorts.npz', allow_pickle=False) as c_npz:
        cohorts = {k: c_npz[k] for k in ('core', 'collar', 'eligible')}
    avg_mat, comp_labels = _adjacency_average(source)
    before = compute_mesh_coherence(source32, cohorts, source_normals=source32.vertex_normals, avg_matrix=avg_mat, comp_labels=comp_labels)
    after_target = compute_mesh_coherence(target32, cohorts, source_normals=source32.vertex_normals, avg_matrix=avg_mat, comp_labels=comp_labels)
    after_s5d = compute_mesh_coherence(s5d_cand32, cohorts, source_normals=source32.vertex_normals, avg_matrix=avg_mat, comp_labels=comp_labels)
    dihedral_target = compute_dihedral_stability(source32, target32, cohorts)
    dihedral_s5d = compute_dihedral_stability(source32, s5d_cand32, cohorts)

    report = {
        'case': case_name,
        'object': obj_name,
        'cohorts_denominators': {k: int(len(v)) for k, v in cohorts.items()},
        'organic_target_sha256': proposal.receipt['candidate_sha256'],
        'stage5d_target_sha256': geometry_hash(family.load_npz(fix_dir / 'stage5d-target.npz').vertices, source.faces),
        'coherence_before': before,
        'coherence_organic_target_float32': after_target,
        'coherence_stage5d_candidate_float32': after_s5d,
        'dihedral_organic_target': dihedral_target,
        'dihedral_stage5d_candidate': dihedral_s5d,
        'delivered_original_bytes_exact': sha(out_dir / 'delivered.glb') == sha(orig_glb),
    }
    atomic_write_json(out_dir / 'report.json', report)
    return report


def run_broad_laplacian_negative_control(
    source: trimesh.Trimesh,
    source32: trimesh.Trimesh,
    orig_glb: Path,
    ref_cam: MaterialCamera,
    ref_alpha: np.ndarray,
    panda_depths_path: Path,
    profile: dict,
    out_dir: Path,
    *,
    box_min: tuple[float, float, float] = (0.30, 0.30, 0.60),
    box_max: tuple[float, float, float] = (0.70, 0.85, 1.00),
    iterations: int = 16,
    factor: float = 0.5,
) -> dict[str, object]:
    """Apply unmasked broad uniform Laplacian smoothing over panda face/body and verify ROI rejection."""
    out_dir.mkdir(parents=True, exist_ok=True)
    q = (np.asarray(source.vertices) - source.bounds[0]) / source.extents
    mask = ((q >= np.asarray(box_min)) & (q <= np.asarray(box_max))).all(axis=1)
    avg_mat, _ = _adjacency_average(source)
    cur = np.asarray(source.vertices, dtype=np.float64).copy()
    for _ in range(iterations):
        cur[mask] += factor * (avg_mat @ cur - cur)[mask]

    cand = trimesh.Trimesh(cur, source.faces.copy(), process=False)
    np.savez(out_dir / 'candidate.npz', vertices=cand.vertices, faces=cand.faces)
    cand.export(out_dir / 'candidate.glb')
    exported = load_mesh((out_dir / 'candidate.glb').read_bytes())

    roi_cfg = profile['protected_rois_and_silhouette']['panda']
    roi_size = int(roi_cfg['roi_grid_size'])
    roi_diffs: dict[str, dict[str, object]] = {}
    violated_rois: list[str] = []
    with np.load(panda_depths_path, allow_pickle=False) as d_npz:
        for roi_name, roi_box in roi_cfg['front_depth_rois'].items():
            ref_d = d_npz[roi_name]
            cur_d = depth(exported, source, roi_box, size=roi_size)
            abs_diff = np.abs(cur_d - ref_d)
            exact = bool(np.array_equal(ref_d, cur_d))
            max_diff = float(np.nanmax(abs_diff))
            roi_diffs[roi_name] = {
                'exact_equal': exact,
                'max_abs_diff': max_diff,
                'rms_diff': float(np.sqrt(np.nanmean(abs_diff ** 2))),
            }
            if not exact:
                violated_rois.append(roi_name)

    all_ref = np.ones(ref_alpha.shape, dtype=bool)
    src_sil = silhouette(source32, ref_cam, ref_alpha, all_ref)['whole']
    cand_sil = silhouette(exported, ref_cam, ref_alpha, all_ref)['whole']

    must_violate = profile['controls']['synthetic_broad_laplacian_oversmoothing_negative_control']['must_violate']
    violated_expected = all(r in violated_rois for r in must_violate)
    rejected = len(violated_rois) > 0 or cand_sil['iou'] < src_sil['iou']
    choice = 'preserve-source' if rejected else 'review-unqualified'

    shutil.copyfile(orig_glb, out_dir / 'delivered.glb')
    delivered_exact = sha(out_dir / 'delivered.glb') == sha(orig_glb)
    passed = bool(rejected and violated_expected and choice == 'preserve-source' and delivered_exact)

    report = {
        'name': 'broad-laplacian-oversmoothing',
        'kind': 'negative',
        'normalized_box': {'minimum': list(box_min), 'maximum': list(box_max)},
        'iterations': iterations,
        'factor': factor,
        'smoothed_vertices': int(np.count_nonzero(mask)),
        'violated_rois': violated_rois,
        'must_violate': must_violate,
        'roi_diffs': roi_diffs,
        'silhouette': {'source': src_sil, 'candidate': cand_sil, 'delta_iou': float(cand_sil['iou'] - src_sil['iou'])},
        'choice': choice,
        'delivered_original_bytes_exact': delivered_exact,
        'passed': passed,
    }
    atomic_write_json(out_dir / 'report.json', report)
    return report


def _evaluate_invalid_controls(fixture: Path, out_controls: Path, profile: dict) -> list[dict[str, object]]:
    results = []
    for spec in profile['controls']['retained_invalid_source_controls']:
        seed = int(spec['seed'])
        cfix = fixture / 'controls' / f'invalid-{seed}'
        cdir = out_controls / f'invalid-{seed}'
        cdir.mkdir(parents=True)
        in_glb = cfix / 'input.glb'
        mesh_glb = load_mesh(in_glb.read_bytes())
        mesh_npz = family.load_npz(cfix / 'input.npz')
        audit_glb = audit_mesh(mesh_glb, cdir / 'audit_glb')
        audit_npz = audit_mesh(mesh_npz, cdir / 'audit_npz')
        shutil.copyfile(in_glb, cdir / 'delivered.glb')
        delivered_exact = sha(cdir / 'delivered.glb') == sha(in_glb)

        si_glb = int(audit_glb['self_intersecting_face_count'])
        si_npz = int(audit_npz['self_intersecting_face_count'])
        struct_ok = bool(audit_glb['no_detected_defects'] and audit_npz['no_detected_defects'])
        choice = 'review-control' if struct_ok else 'reject-control'
        passed = bool(
            si_glb == spec['source_self_intersecting_faces']
            and si_npz == spec['source_self_intersecting_faces']
            and not struct_ok
            and choice == spec['expected_choice']
            and delivered_exact
        )
        row = {
            'seed': seed,
            'source_geometry_sha256': spec['source_geometry_sha256'],
            'source_self_intersecting_faces': si_glb,
            'source_npz_self_intersecting_faces': si_npz,
            'structurally_qualified': struct_ok,
            'choice': choice,
            'delivered_original_bytes_exact': delivered_exact,
            'passed': passed,
        }
        atomic_write_json(cdir / 'report.json', row)
        results.append(row)
    return results


def run(fixture: Path, output: Path) -> None:
    """Execute full Stage5k verification against a frozen fixture."""
    manifest = load_fixture(fixture)
    profile = read(fixture / 'profile.json')
    edit_profile = read(fixture / 'edit-profile.json')
    clearance_profile = read(fixture / 'clearance-profile.json')

    output.mkdir(parents=True, exist_ok=False)
    t_start = time.monotonic()

    with family.Resources() as resources:
        primary_reports: dict[str, dict] = {}
        stale_negatives: list[dict] = []
        for case_name, obj_name in (('panda-body', 'panda'), ('car-hood', 'car')):
            case_fix = fixture / case_name
            case_out = output / case_name
            case_out.mkdir()
            rest_rep, parent_val, parent_mesh, cohorts = _evaluate_rest_parent(
                case_name, obj_name, case_fix, case_out / 'rest_parent', profile, clearance_profile
            )
            edits_rep = _evaluate_edits(
                case_name,
                obj_name,
                case_fix,
                case_out,
                parent_val,
                parent_mesh,
                rest_rep,
                cohorts,
                profile,
                edit_profile,
                clearance_profile,
            )
            if edits_rep['stale_token_and_tamper_negatives']:
                stale_negatives = edits_rep['stale_token_and_tamper_negatives']

            rest_outcome = rest_rep['outcome_classification']
            case_outcome = classify_outcome(
                source_valid=rest_outcome['source_valid'],
                proposal_reproducible=bool(rest_outcome['proposal_reproducible'] and edits_rep['all_edits_reproducible']),
                structural_and_path_gates_pass=bool(rest_outcome['structural_and_path_gates_pass'] and edits_rep['all_edits_structurally_qualified']),
                protected_geometry_and_reference_checks_pass=bool(
                    rest_outcome['protected_geometry_and_reference_checks_pass']
                    and all(e['protection']['passed'] for e in edits_rep['edits'])
                ),
                local_coherence_and_dihedral_pass=rest_outcome['local_coherence_and_dihedral_tolerances_pass'],
                fresh_session_persistence_and_export_pass=bool(
                    rest_outcome['fresh_session_persistence_and_export_pass']
                    and edits_rep['session_closed']
                    and edits_rep['fresh_session_persistence']['passed']
                ),
                independent_3d_clean_truth_available=False,
                delivered_original_bytes_exact=bool(rest_rep['delivered_original_bytes_exact'] and edits_rep['all_edits_delivered_original_bytes_exact']),
            )
            case_rep = {
                'case': case_name,
                'object': obj_name,
                'rest_parent': rest_rep,
                'bounded_edits': edits_rep,
                'outcome_classification': case_outcome,
            }
            atomic_write_json(case_out / 'report.json', case_rep)
            primary_reports[case_name] = case_rep

        secondary_reports = {
            'panda-central-belly': _evaluate_secondary_case('panda-central-belly', 'panda', fixture / 'secondary/panda-central-belly', output / 'secondary/panda-central-belly'),
            'car-central-hood': _evaluate_secondary_case('car-central-hood', 'car', fixture / 'secondary/car-central-hood', output / 'secondary/car-central-hood'),
        }

        controls_out = output / 'controls'
        controls_out.mkdir()
        panda_fix = fixture / 'panda-body'
        panda_src = load_mesh((panda_fix / 'original.glb').read_bytes())
        panda_src32 = trimesh.Trimesh(panda_src.vertices.astype(np.float32).astype(np.float64), panda_src.faces, process=False)
        panda_cam = MaterialCamera.from_dict(read(panda_fix / 'camera.json'))
        panda_alpha = np.asarray(Image.open(panda_fix / 'input.png').convert('RGBA'))[:, :, 3] > 127
        broad_neg = run_broad_laplacian_negative_control(
            panda_src,
            panda_src32,
            panda_fix / 'original.glb',
            panda_cam,
            panda_alpha,
            panda_fix / 'prior-protected-depths.npz',
            profile,
            controls_out / 'broad_laplacian_oversmoothing',
        )
        invalid_ctrls = _evaluate_invalid_controls(fixture, controls_out, profile)

        identity_ctrl = {
            'name': 'identity-control',
            'kind': 'positive',
            'panda_identity_passed': primary_reports['panda-body']['bounded_edits']['edits'][0]['structurally_qualified'],
            'car_identity_passed': primary_reports['car-hood']['bounded_edits']['edits'][0]['structurally_qualified'],
            'passed': bool(
                primary_reports['panda-body']['bounded_edits']['edits'][0]['structurally_qualified']
                and primary_reports['car-hood']['bounded_edits']['edits'][0]['structurally_qualified']
            ),
        }
        atomic_write_json(controls_out / 'identity_control.json', identity_ctrl)

        feature_ctrl = {
            'name': 'intentional-feature-preservation-control',
            'kind': 'positive',
            'panda_protection_passed': primary_reports['panda-body']['rest_parent']['protection']['passed'],
            'car_protection_passed': primary_reports['car-hood']['rest_parent']['protection']['passed'],
            'passed': bool(
                primary_reports['panda-body']['rest_parent']['protection']['passed']
                and primary_reports['car-hood']['rest_parent']['protection']['passed']
            ),
        }
        atomic_write_json(controls_out / 'intentional_feature_preservation.json', feature_ctrl)

    load_fixture(fixture)

    per_case_outcomes = {k: v['outcome_classification'] for k, v in primary_reports.items()}
    overall_outcome = classify_outcome(
        source_valid=all(o['source_valid'] for o in per_case_outcomes.values()),
        proposal_reproducible=all(o['proposal_reproducible'] for o in per_case_outcomes.values()),
        structural_and_path_gates_pass=all(o['structural_and_path_gates_pass'] for o in per_case_outcomes.values()),
        protected_geometry_and_reference_checks_pass=all(o['protected_geometry_and_reference_checks_pass'] for o in per_case_outcomes.values()),
        local_coherence_and_dihedral_pass=all(o['local_coherence_and_dihedral_tolerances_pass'] for o in per_case_outcomes.values()),
        fresh_session_persistence_and_export_pass=all(o['fresh_session_persistence_and_export_pass'] for o in per_case_outcomes.values()),
        independent_3d_clean_truth_available=False,
        delivered_original_bytes_exact=all(o['delivered_original_bytes_exact'] for o in per_case_outcomes.values()),
    )

    final_report = {
        'schema': 'genie.stage5k.real-quality-results',
        'version': 1,
        'fixture_sha256': sha(fixture / 'fixture.json'),
        'profile_sha256': manifest['profile_sha256'],
        'host_ram_reserve_bytes': 0,
        'resources': resources.data,
        'seconds': time.monotonic() - t_start,
        'primary_cases': primary_reports,
        'secondary_comparisons': secondary_reports,
        'controls': {
            'identity_control': identity_ctrl,
            'intentional_feature_preservation_control': feature_ctrl,
            'synthetic_broad_laplacian_oversmoothing_negative_control': broad_neg,
            'retained_invalid_source_controls': invalid_ctrls,
            'stale_token_and_tamper_session_negatives': stale_negatives,
        },
        'per_case_outcome_classification': per_case_outcomes,
        'outcome_classification': overall_outcome,
        'user_approval_state': overall_outcome['user_approval_state'],
        'product_approved': False,
        'real_delivery_activated': False,
    }
    atomic_write_json(output / 'report.json', final_report)
    print(json.dumps({
        'status': 'completed',
        'seconds': final_report['seconds'],
        'report_sha256': sha(output / 'report.json'),
        'per_case_criteria': {k: v['declared_real_quality_criteria'] for k, v in per_case_outcomes.items()},
        'overall_criteria': overall_outcome['declared_real_quality_criteria'],
        'stale_negatives_passed': f"{sum(n['passed'] for n in stale_negatives)}/{len(stale_negatives)}",
        'broad_smoothing_rejected': broad_neg['passed'],
        'invalid_controls_rejected': all(c['passed'] for c in invalid_ctrls),
        'product_approved': False,
        'real_delivery_activated': False,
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
        atomic_write_json(out / 'freeze-resources.json', resource.data)
    else:
        fix = args.fixture.resolve()
        out = (args.output or DEFAULT_OUTPUT).resolve()
        run(fix, out)


if __name__ == '__main__':
    main()
