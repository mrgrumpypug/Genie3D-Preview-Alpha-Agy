"""Unit tests for Stage5k-R reference confidence, sliver-safe redraw, and RAM policy."""
from __future__ import annotations

import ast
from copy import deepcopy
import dataclasses
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
import trimesh

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from genie3d_api.fusion_evidence import EvidenceBundle, compute_support, render_depth, surface_labels
from genie3d_api.materials.observations import MaterialCamera, look_at_camera, render_buffers
from genie3d_api.surfaces import (
    analysis_v3,
    detail_atlas_v3 as parent_api,
    edited_detail_v3 as edit,
    guided_redraw_v3 as gr,
    intent,
    organic_v3,
    path_clearance_v3 as path_clr,
    reference_confidence_v3 as rc,
    subdivision,
    synchronized_edit_v3 as sync_edit,
)
from genie3d_api.surfaces.autocorrect import separation_guard
from scripts.diagnostics import surface_v3_real_quality_verify as rq

STAGE5KR_PROFILE_PATH = ROOT / 'docs/agent/SURFACE_V3_STAGE5KR_PROFILE.json'
STAGE5KR_CHECKPOINT_DIR = ROOT / 'output/verification/surface-v3-stage5kr-20261116-checkpoint'
STAGE5H_PROFILE_PATH = ROOT / 'docs/agent/SURFACE_V3_STAGE5H_PROFILE.json'
STAGE5I_PROFILE_PATH = ROOT / 'docs/agent/SURFACE_V3_STAGE5I_PROFILE.json'
STAGE5J_PROFILE_PATH = ROOT / 'docs/agent/SURFACE_V3_STAGE5J_PROFILE.json'


def _make_sphere_bump_and_band() -> tuple[trimesh.Trimesh, np.ndarray, MaterialCamera, dict[str, np.ndarray]]:
    """Create a sphere with a smooth bumpy front patch, sharp-edged front band, and occluded shell."""
    sph = trimesh.creation.icosphere(subdivisions=4, radius=0.5)
    v = sph.vertices.copy()
    taper = np.clip((v[:, 2] - 0.20) / 0.15, 0.0, 1.0) * np.clip((v[:, 1] - 0.08) / 0.12, 0.0, 1.0)
    bump = 0.015 * taper * np.sin(36.0 * v[:, 0]) * np.cos(36.0 * v[:, 1])
    radial_dir = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
    v += radial_dir * bump[:, None]
    sph = trimesh.Trimesh(v, sph.faces.copy(), process=False)
    n_main = len(sph.vertices)

    occluded = trimesh.creation.icosphere(subdivisions=2, radius=0.12)
    occluded.vertices = occluded.vertices + np.array([0.0, 0.0, -0.85], dtype=np.float64)
    mesh = trimesh.util.concatenate([sph, occluded])

    cam = look_at_camera(
        np.array([0.0, 0.0, 2.2], dtype=np.float64),
        np.array([0.0, 0.0, 0.0], dtype=np.float64),
        256,
        256,
        fov=35.0,
        source_id='synthetic-sphere',
    )
    depth, fids, bary = render_buffers(mesh, cam)
    vis = (fids >= 0) & (depth > 0.0)
    rgba = np.zeros((256, 256, 4), dtype=np.uint8)
    ys, xs = np.nonzero(vis)
    tris = mesh.faces[fids[ys, xs]]
    hit_pts = (mesh.vertices[tris] * bary[ys, xs, :, None]).sum(axis=1)
    colors = np.full((len(ys), 3), [190, 180, 170], dtype=np.uint8)
    in_band = (hit_pts[:, 1] >= -0.18) & (hit_pts[:, 1] <= -0.05)
    colors[in_band] = [20, 20, 25]
    rgba[ys, xs, :3] = colors
    rgba[ys, xs, 3] = 255

    v_main = mesh.vertices[:n_main]
    regions = {
        'back_facing': np.flatnonzero(v_main[:, 2] < -0.15),
        'occluded_shell': np.arange(n_main, len(mesh.vertices), dtype=np.int64),
        'smooth_bumpy_front': np.flatnonzero((v_main[:, 2] > 0.30) & (v_main[:, 1] > 0.16)),
        'smooth_unbumped_front': np.flatnonzero((v_main[:, 2] > 0.30) & (v_main[:, 1] < -0.22)),
        'band_edge_front': np.flatnonzero((v_main[:, 2] > 0.30) & (np.abs(v_main[:, 1] + 0.05) < 0.04)),
    }
    return mesh, rgba, cam, regions


def _make_grid_faces(n: int) -> np.ndarray:
    faces = []
    for i in range(n - 1):
        for j in range(n - 1):
            a = i * n + j
            b = a + 1
            c = (i + 1) * n + j
            d = c + 1
            faces.append([a, c, b])
            faces.append([b, c, d])
    return np.asarray(faces, dtype=np.int64)


def _build_minimal_intent(mesh: trimesh.Trimesh, protected_ids: list[int]) -> tuple[intent.IntentBundle, dict]:
    """Construct a valid Stage2 preserve-only IntentBundle with specified hard-locked vertices."""
    binding = intent.source_reference(mesh)
    cfg_dict = json.loads(intent._json(dataclasses.asdict(analysis_v3.AnalysisConfig()), intent.MAX_GRAPH_BYTES))
    report = {
        'version': 1,
        'stage': 'recognition-only',
        'accepted': False,
        'policy': 'preserve',
        'source': binding,
        'config': cfg_dict,
        'features': [],
        'curves': [],
        'multiscale': {'source_anchors': [{'source_vertex': 0, 'source_face': 0, 'barycentric': [1.0, 0.0, 0.0]}]},
        'protected_vertices': sorted(set(protected_ids)),
        'unknown_vertices': [],
    }
    return intent.from_analysis(report, mesh, binding), binding


def _make_bumpy_curved_sheet(scale: float = 1.0, n: int = 25):
    """Build a curved sheet with a crisp step/ridge at x=0.14*scale and smooth bumpy patch at x<0.02*scale."""
    xs = np.linspace(-0.5, 0.5, n) * scale
    ys = np.linspace(-0.5, 0.5, n) * scale
    gx, gy = np.meshgrid(xs, ys, indexing='ij')
    sx, sy = gx / scale, gy / scale
    z_base = 0.08 * scale * (1.0 - sx ** 2 - sy ** 2)
    ridge = 0.015 * scale * np.tanh(30.0 * (sx - 0.14))
    bump_env = (
        np.clip((0.02 - sx) / 0.08, 0.0, 1.0)
        * np.clip((0.36 - np.maximum(np.abs(sx + 0.16), np.abs(sy))) / 0.10, 0.0, 1.0)
    )
    bumps = 0.005 * scale * bump_env * np.sin(24.0 * sx) * np.cos(24.0 * sy)
    pts = np.stack([gx.ravel(), gy.ravel(), (z_base + ridge + bumps).ravel()], axis=1)
    mesh = trimesh.Trimesh(pts, _make_grid_faces(n), process=False)

    cam = look_at_camera(
        np.array([0.0, 0.0, 2.2 * scale], dtype=np.float64),
        np.array([0.0, 0.0, 0.0], dtype=np.float64),
        256,
        256,
        fov=35.0,
        source_id='sheet-front',
    )
    depth, fids, bary = render_buffers(mesh, cam)
    vis = (fids >= 0) & (depth > 0.0)
    rgba = np.zeros((256, 256, 4), dtype=np.uint8)
    ys_p, xs_p = np.nonzero(vis)
    tris = mesh.faces[fids[ys_p, xs_p]]
    hit = (mesh.vertices[tris] * bary[ys_p, xs_p, :, None]).sum(axis=1)
    col = np.full((len(ys_p), 3), [190, 185, 175], dtype=np.uint8)
    col[hit[:, 0] > 0.14 * scale] = [30, 30, 35]
    rgba[ys_p, xs_p, :3] = col
    rgba[ys_p, xs_p, 3] = 255

    border = np.zeros(len(pts), dtype=bool)
    for i in range(n):
        for j in range(n):
            if i <= 1 or i >= n - 2 or j <= 1 or j >= n - 2:
                border[i * n + j] = True
    allowed_ids = sorted(np.flatnonzero(~border).tolist())
    protected_ids = sorted(np.flatnonzero(border).tolist())
    bundle, binding = _build_minimal_intent(mesh, protected_ids)
    ann = organic_v3.annotation(mesh, allowed_ids, protected_ids, provenance='synthetic-bumpy-sheet')
    ref_conf = rc.from_single_image(mesh, rgba, cam)
    profile = {
        'maximum_movement_extent_fraction': 0.008,
        'target_max_dihedral_delta_degrees': 6.0,
        'selection': {
            'iterations': 8,
            'lambda': 0.5,
            'mu': -0.53,
            'erosion_edge_lengths': 1.0,
            'collar_edge_lengths': 2.0,
            'minimum_core': 32,
            'maximum_movement_extent_fraction': 0.008,
        },
    }
    return mesh, bundle, binding, ann, ref_conf, profile


def _independent_cotangent_rms(mesh: trimesh.Trimesh, vertex_ids: np.ndarray) -> float:
    """Independent Stage5k area-normalized cotangent Laplacian RMS check."""
    return rq._cotangent_laplacian_rms(mesh, np.asarray(vertex_ids, dtype=np.int64))


def _independent_dihedrals_deg(mesh: trimesh.Trimesh) -> np.ndarray:
    adj = mesh.face_adjacency
    n0 = mesh.face_normals[adj[:, 0]]
    n1 = mesh.face_normals[adj[:, 1]]
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(n0, n1), axis=1), np.einsum('ij,ij->i', n0, n1)))


def _assert_no_ram_guards_in_module(testcase: unittest.TestCase, rel_path: str) -> None:
    """Audit Python source AST for prohibited psutil/host-RAM admission guards."""
    path = ROOT / rel_path
    source = path.read_text(encoding='utf-8')
    tree = ast.parse(source, filename=str(path))
    imported = set()
    called_attrs = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split('.')[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split('.')[0])
        elif isinstance(node, ast.Attribute):
            called_attrs.add(node.attr)
    testcase.assertNotIn('psutil', imported, f'Unexpected psutil import in {rel_path}')
    for forbidden in ('virtual_memory', 'swap_memory', 'avail_ram', 'available_ram'):
        testcase.assertNotIn(forbidden, called_attrs, f'Unexpected RAM guard attribute {forbidden} in {rel_path}')
    testcase.assertIn('HOST_RAM_RESERVE_BYTES = 0', source, f'Expected HOST_RAM_RESERVE_BYTES = 0 in {rel_path}')


class ReferenceGuidedRedrawTests(unittest.TestCase):
    def test_single_view_sphere_bump_sharp_band_and_validation(self) -> None:
        mesh, rgba, cam, regions = _make_sphere_bump_and_band()
        orig_v = mesh.vertices.copy()
        orig_f = mesh.faces.copy()
        orig_rgba = rgba.copy()

        bundle = rc.from_single_image(mesh, rgba, cam)
        np.testing.assert_array_equal(mesh.vertices, orig_v)
        np.testing.assert_array_equal(mesh.faces, orig_f)
        np.testing.assert_array_equal(rgba, orig_rgba)

        self.assertEqual(bundle['schema'], rc.SCHEMA)
        self.assertEqual(bundle['version'], 1)
        self.assertEqual(bundle['mode'], 'single_view')
        self.assertEqual(bundle['host_ram_reserve_bytes'], 0)
        self.assertEqual(bundle['view_count'], 1)
        self.assertEqual(bundle['vertex_count'], len(mesh.vertices))
        rc.validate_confidence_bundle(bundle, mesh)

        for name in rc.CHANNEL_NAMES:
            arr = bundle[name]
            self.assertEqual(arr.dtype, np.float64)
            self.assertEqual(arr.shape, (len(mesh.vertices),))
            self.assertTrue(np.isfinite(arr).all())
            self.assertGreaterEqual(float(arr.min()), 0.0)
            self.assertLessEqual(float(arr.max()), 1.0)

        # Back-facing and occluded shell vertices must get exact zero visibility/confidence.
        for key in ('back_facing', 'occluded_shell'):
            ids = regions[key]
            self.assertEqual(float(bundle['visibility_confidence'][ids].max()), 0.0)
            self.assertEqual(float(bundle['smooth_redraw_confidence'][ids].max()), 0.0)
            self.assertEqual(float(bundle['detail_boost_confidence'][ids].max()), 0.0)

        # Flat-color bumpy front patch must have high smooth_redraw_confidence and elevated mesh roughness.
        bumpy = regions['smooth_bumpy_front']
        unbumped = regions['smooth_unbumped_front']
        edge_band = regions['band_edge_front']
        self.assertGreater(float(bundle['smooth_redraw_confidence'][bumpy].mean()), 0.70)
        self.assertGreater(float(bundle['smooth_redraw_confidence'][bumpy].min()), 0.50)
        self.assertGreater(
            float(bundle['mesh_roughness_energy'][bumpy].mean()),
            float(bundle['mesh_roughness_energy'][unbumped].mean()) * 1.5,
        )
        self.assertLess(float(bundle['detail_boost_confidence'][bumpy].max()), 0.05)

        # Crisp photo edge band must trigger high detail_boost_confidence.
        self.assertGreater(float(bundle['detail_boost_confidence'][edge_band].max()), 0.85)
        self.assertGreater(float(bundle['detail_boost_confidence'][edge_band].mean()), 0.45)

        # Deterministic output and alternate input formats match bit-for-bit.
        bundle_repeat = rc.from_single_image(mesh, rgba, cam)
        self.assertEqual(bundle['bundle_sha256'], bundle_repeat['bundle_sha256'])
        for name in rc.CHANNEL_NAMES:
            np.testing.assert_array_equal(bundle[name], bundle_repeat[name])

        bundle_tuple = rc.from_single_image(mesh, (rgba[..., :3], rgba[..., 3]), cam.to_dict())
        self.assertEqual(bundle['bundle_sha256'], bundle_tuple['bundle_sha256'])
        bundle_pil = rc.from_single_image(mesh, Image.fromarray(rgba, mode='RGBA'), cam)
        self.assertEqual(bundle['bundle_sha256'], bundle_pil['bundle_sha256'])

        # Validation rejects tampered hashes, NaNs, out-of-range values, wrong mesh, and RAM reserve != 0.
        tampered_hash = deepcopy(bundle)
        tampered_hash['bundle_sha256'] = ('0' if bundle['bundle_sha256'][0] != '0' else '1') + bundle['bundle_sha256'][1:]
        with self.assertRaises(ValueError):
            rc.validate_confidence_bundle(tampered_hash, mesh)

        tampered_data = deepcopy(bundle)
        tampered_data['smooth_redraw_confidence'][bumpy[0]] = 0.0
        with self.assertRaises(ValueError):
            rc.validate_confidence_bundle(tampered_data, mesh)

        nan_bundle = deepcopy(bundle)
        nan_bundle['visibility_confidence'][0] = np.nan
        with self.assertRaises(ValueError):
            rc.validate_confidence_bundle(nan_bundle, mesh)

        oob_bundle = deepcopy(bundle)
        oob_bundle['detail_boost_confidence'][0] = 1.05
        with self.assertRaises(ValueError):
            rc.validate_confidence_bundle(oob_bundle, mesh)

        ram_bundle = deepcopy(bundle)
        ram_bundle['host_ram_reserve_bytes'] = 4096
        ram_bundle['bundle_sha256'] = rc._compute_bundle_sha256(ram_bundle)
        with self.assertRaises(ValueError):
            rc.validate_confidence_bundle(ram_bundle, mesh)

        other_mesh = mesh.copy()
        other_mesh.vertices[0, 0] += 1e-4
        with self.assertRaises(ValueError):
            rc.validate_confidence_bundle(bundle, other_mesh)

        # JSON summary check and cancellation propagation.
        summary = rc.to_json_summary(bundle)
        self.assertEqual(json.loads(json.dumps(summary, allow_nan=False)), summary)
        self.assertEqual(summary['host_ram_reserve_bytes'], 0)
        self.assertEqual(summary['bundle_sha256'], bundle['bundle_sha256'])
        self.assertEqual(set(summary['channels']), set(rc.CHANNEL_NAMES))

        def _cancel():
            raise InterruptedError('user cancelled')

        with self.assertRaises(InterruptedError):
            rc.from_single_image(mesh, rgba, cam, check_cancel=_cancel)

    def test_multi_view_photogrammetry_evidence(self) -> None:
        mesh = trimesh.creation.icosphere(subdivisions=3, radius=0.5)
        cams = [
            look_at_camera(np.array([-0.4, 0.0, 2.2]), np.array([0.0, 0.0, 0.0]), 128, 128, fov=35.0, source_id='v0'),
            look_at_camera(np.array([0.4, 0.0, 2.2]), np.array([0.0, 0.0, 0.0]), 128, 128, fov=35.0, source_id='v1'),
            look_at_camera(np.array([0.0, 0.4, 2.2]), np.array([0.0, 0.0, 0.0]), 128, 128, fov=35.0, source_id='v2'),
        ]
        depths, intrinsics, extrinsics, confs, masks, sids = [], [], [], [], [], []
        conflict_box = (
            (np.arange(128)[:, None] >= 36)
            & (np.arange(128)[:, None] <= 50)
            & (np.arange(128)[None, :] >= 70)
            & (np.arange(128)[None, :] <= 84)
        )
        for idx, cam in enumerate(cams):
            d = render_depth(mesh, cam.intrinsics, cam.world_to_camera, (128, 128))
            m = d > 0.0
            if idx in (1, 2):
                m[:, :64] = False
                d[:, :64] = 0.0
            d_obs = d.copy()
            d_obs[conflict_box & m] += 0.5
            depths.append(d_obs)
            intrinsics.append(cam.intrinsics)
            extrinsics.append(cam.world_to_camera)
            confs.append(np.where(m, 0.9, 0.0).astype(np.float32))
            masks.append(m)
            sids.append(cam.source_id)

        ev_raw = EvidenceBundle(
            depth=np.stack(depths).astype(np.float32),
            intrinsics=np.stack(intrinsics).astype(np.float64),
            extrinsics=np.stack(extrinsics).astype(np.float64),
            confidence=np.stack(confs).astype(np.float32),
            masks=np.stack(masks),
            source_ids=sids,
        )
        b_auto = rc.from_photogrammetry_evidence(mesh, ev_raw)
        self.assertIsNone(ev_raw.support)
        self.assertIsNone(ev_raw.conflict)

        ev = deepcopy(ev_raw)
        compute_support(ev)
        b = rc.from_photogrammetry_evidence(mesh, ev)
        self.assertEqual(b['bundle_sha256'], b_auto['bundle_sha256'])
        rc.validate_confidence_bundle(b, mesh)

        self.assertEqual(b['mode'], 'multi_view')
        self.assertEqual(b['view_count'], 3)
        self.assertEqual(b['host_ram_reserve_bytes'], 0)
        self.assertGreater(b['supported_fraction'], 0.05)
        self.assertGreater(b['conflict_fraction'], 0.0)

        labels = surface_labels(mesh, ev)
        supported = labels == 1
        single_view = (labels == 0) & (b['visibility_confidence'] > 0.0)
        conflicted = labels == 2
        back_side = mesh.vertices[:, 2] < -0.20

        self.assertTrue(supported.any() and single_view.any() and conflicted.any() and back_side.any())
        self.assertGreater(
            float(b['visibility_confidence'][supported].mean()),
            float(b['visibility_confidence'][single_view].mean()),
        )
        self.assertGreater(
            float(b['visibility_confidence'][supported].mean()),
            float(b['visibility_confidence'][conflicted].mean()),
        )
        self.assertGreater(
            float(b['smooth_redraw_confidence'][supported].mean()),
            float(b['smooth_redraw_confidence'][single_view].mean()),
        )
        self.assertEqual(float(b['smooth_redraw_confidence'][conflicted].max()), 0.0)
        self.assertEqual(float(b['visibility_confidence'][back_side].max()), 0.0)

        with tempfile.TemporaryDirectory() as tmp:
            img_paths = []
            scale_px = np.array([[0.5, 0.0, 0.0], [0.0, 0.5, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
            px_tfs = np.stack([scale_px] * 3)
            ev_px = EvidenceBundle(
                depth=ev.depth.copy(),
                intrinsics=ev.intrinsics.copy(),
                extrinsics=ev.extrinsics.copy(),
                confidence=ev.confidence.copy(),
                masks=ev.masks.copy(),
                source_ids=list(ev.source_ids),
                pixel_transforms=px_tfs,
                support=ev.support.copy(),
                conflict=ev.conflict.copy(),
            )
            for idx in range(3):
                arr = np.full((256, 256, 4), [180, 180, 180, 255], dtype=np.uint8)
                arr[128:, :, :3] = [25, 25, 30]
                p = Path(tmp) / f'view_{idx}.png'
                Image.fromarray(arr, mode='RGBA').save(p)
                img_paths.append(p)
            b_img = rc.from_photogrammetry_evidence(mesh, ev_px, image_paths=img_paths)
            rc.validate_confidence_bundle(b_img, mesh)
            self.assertGreater(float(b_img['photo_gradient_energy'][supported].max()), 0.25)
            self.assertGreater(float(b_img['detail_boost_confidence'][supported].max()), 0.35)

    def test_regularize_sliver_displacements_0_1_deg_stress(self) -> None:
        n = 23
        xs = np.linspace(0.0, 1.0, n)
        ys = np.linspace(0.0, 1.0, n)
        gx, gy = np.meshgrid(xs, ys, indexing='ij')
        pts_xy = np.stack([gx.ravel(), gy.ravel()], axis=1)
        faces = _make_grid_faces(n)

        # Inject a 0.1 deg needle sliver triangle inside the core at (16, 16) near edge (16,15)-(17,15).
        si, sj = 16, 16
        a_id, c_id, b_id = si * n + (sj - 1), (si + 1) * n + (sj - 1), si * n + sj
        pa2, pc2 = pts_xy[a_id], pts_xy[c_id]
        edge_len = float(np.linalg.norm(pc2 - pa2))
        pts_xy[b_id] = pa2 + 0.05 * (pc2 - pa2) + np.array([0.0, 1.0], dtype=np.float64) * (
            np.tan(np.deg2rad(0.1)) * 0.95 * edge_len
        )

        r2 = (pts_xy[:, 0] - 0.38) ** 2 + (pts_xy[:, 1] - 0.38) ** 2
        bump = 0.0015 * np.exp(-r2 / (2.0 * 0.06 ** 2))
        pts = np.column_stack([pts_xy, bump])

        src = trimesh.Trimesh(pts, faces, process=False)
        qm = gr.triangle_quality_metrics(src)
        self.assertEqual(qm['host_ram_reserve_bytes'], 0)
        self.assertLess(float(qm['min_angle_deg'].min()), 0.15)
        self.assertGreaterEqual(qm['sliver_face_count'], 1)
        self.assertTrue(qm['sliver_vertices'][b_id])
        self.assertGreater(float(qm['aspect_ratio'].max()), 15.0)
        self.assertLess(float(qm['face_quality'].min()), 0.08)

        # Smooth cubic ramp weights over 3 collar rings (matching organic_v3.plan).
        weights = np.zeros(len(pts), dtype=np.float64)
        for i in range(n):
            for j in range(n):
                d_edge = min(i, n - 1 - i, j, n - 1 - j)
                u = np.clip((d_edge - 1.0) / 3.0, 0.0, 1.0)
                weights[i * n + j] = u * u * (3.0 - 2.0 * u)
        locked = weights == 0.0

        # Propose smooth Sobolev bump denoising on eligible interior + aggressive spike on 0.1 deg sliver.
        edges = np.asarray(src.edges_unique, dtype=np.int64)
        rows = np.r_[edges[:, 0], edges[:, 1]]
        cols = np.r_[edges[:, 1], edges[:, 0]]
        adj = coo_matrix((np.ones(len(rows), dtype=np.float64), (rows, cols)), shape=(len(pts), len(pts))).tocsr()
        deg = np.asarray(adj.sum(axis=1)).ravel()
        lap = diags(deg) - adj
        dt = 2.0 * weights
        mat = diags(1.0 / np.maximum(dt, 1e-12)) + lap
        target = pts.copy()
        target[:, 2] = spsolve(mat.tocsc(), pts[:, 2] / np.maximum(dt, 1e-12))
        target[locked] = pts[locked]
        target[b_id, 2] += 0.006

        # Unregularized spike causes severe (>40 deg) dihedral distortion.
        d_src = _independent_dihedrals_deg(src)
        d_raw = _independent_dihedrals_deg(trimesh.Trimesh(target, faces, process=False))
        self.assertGreater(float(np.abs(d_raw - d_src).max()), 40.0)

        out_pts, rec = gr.regularize_sliver_displacements(
            src,
            target,
            weights,
            max_dihedral_deg=6.0,
        )
        self.assertTrue(rec['passed'])
        self.assertTrue(rec['coherence_fast_passed'])
        self.assertEqual(rec['host_ram_reserve_bytes'], 0)
        self.assertEqual(rec['locked_max_displacement'], 0.0)
        self.assertTrue(rec['orientation_canonical']['passed'])
        self.assertTrue(rec['orientation_float32']['passed'])

        # Exact zero-weight locks in both canonical Float64 and exported Float32.
        np.testing.assert_array_equal(out_pts[locked], pts[locked])
        out32_pts = out_pts.astype(np.float32).astype(np.float64)
        src32_pts = pts.astype(np.float32).astype(np.float64)
        np.testing.assert_array_equal(out32_pts[locked], src32_pts[locked])

        # Independent dihedral spike clamping check (< max_dihedral_deg == 6.0 and << 10.0 deg).
        cand = trimesh.Trimesh(out_pts, faces, process=False)
        cand32 = trimesh.Trimesh(out32_pts, faces, process=False)
        src32 = trimesh.Trimesh(src32_pts, faces, process=False)
        dd64 = np.abs(_independent_dihedrals_deg(cand) - d_src)
        dd32 = np.abs(_independent_dihedrals_deg(cand32) - _independent_dihedrals_deg(src32))
        self.assertLessEqual(float(dd64.max()), 6.0 + 1e-9)
        self.assertLessEqual(float(dd32.max()), 6.0 + 1e-9)
        self.assertLess(float(dd32.max()), 10.0)

        # Independent cotangent Laplacian RMS must not worsen in core, collar, or eligible.
        core_ids = np.flatnonzero(weights >= 1.0 - 1e-12)
        collar_ids = np.flatnonzero((weights > 0.0) & (weights < 1.0 - 1e-12))
        elig_ids = np.flatnonzero(weights > 0.0)
        f32_floor = rq.float32_roundtrip_floor(cand)
        for cohort_ids in (core_ids, collar_ids, elig_ids):
            self.assertLessEqual(
                _independent_cotangent_rms(cand, cohort_ids),
                _independent_cotangent_rms(src, cohort_ids) + f32_floor,
            )
            self.assertLessEqual(
                _independent_cotangent_rms(cand32, cohort_ids),
                _independent_cotangent_rms(src32, cohort_ids) + f32_floor,
            )

        # Sliver spike is strongly damped while regular interior triangles retain smooth motion.
        sliver_ratio = float(np.linalg.norm(out_pts[b_id] - pts[b_id]) / np.linalg.norm(target[b_id] - pts[b_id]))
        self.assertLess(sliver_ratio, 0.05)

        dist_from_sliver = np.linalg.norm(pts - pts[b_id], axis=1)
        all_disp = np.linalg.norm(target - pts, axis=1)
        reg_ids = np.flatnonzero((weights >= 1.0 - 1e-12) & (dist_from_sliver > 0.25) & (all_disp > 1e-4))
        self.assertGreater(len(reg_ids), 15)
        expected_disp = all_disp[reg_ids]
        actual_disp = np.linalg.norm(out_pts[reg_ids] - pts[reg_ids], axis=1)
        ratios = actual_disp / expected_disp
        self.assertGreater(float(np.median(ratios)), 0.85)
        self.assertGreater(float(actual_disp.max()), 0.90 * float(expected_disp.max()))

        def _cancel():
            raise InterruptedError('cancelled')

        with self.assertRaises(InterruptedError):
            gr.regularize_sliver_displacements(src, target, weights, check_cancel=_cancel)

    def test_propose_reference_artist_redraw_bumpy_sheet_and_ridge(self) -> None:
        mesh, bundle, binding, ann, ref_conf, profile = _make_bumpy_curved_sheet(scale=1.0, n=25)
        cand, rec = gr.propose_reference_artist_redraw(mesh, bundle, binding, ann, ref_conf, profile)

        self.assertEqual(rec['schema'], gr.SCHEMA_CANDIDATE_B)
        self.assertEqual(rec['choice'], 'proposal')
        self.assertFalse(rec['accepted'])
        self.assertFalse(rec['product_approved'])
        self.assertEqual(rec['host_ram_reserve_bytes'], 0)
        self.assertGreater(len(rec['moved_vertices']), 0)

        # Larger displacement than Stage5h's ~2.4e-4 extent-fraction micro-cap, within 0.008 envelope.
        max_frac = float(rec['maximum_movement_extent_fraction'])
        self.assertGreater(max_frac, 2.4e-4)
        self.assertLessEqual(max_frac, 0.008 + 1e-12)

        layout = organic_v3.plan(
            mesh,
            bundle,
            binding,
            ann,
            gr._extract_redraw_params(profile)[0],
        )
        weights = np.asarray(layout['weights'], dtype=np.float64)
        locked = weights == 0.0
        cohorts = {
            'core': np.asarray(layout['core'], dtype=np.int64),
            'collar': np.asarray(layout['collar'], dtype=np.int64),
            'eligible': np.flatnonzero(weights > 0.0),
        }

        # Exact locks in canonical Float64 and exported Float32.
        np.testing.assert_array_equal(cand.vertices[locked], mesh.vertices[locked])
        src32 = trimesh.Trimesh(mesh.vertices.astype(np.float32).astype(np.float64), mesh.faces, process=False)
        cand32 = trimesh.Trimesh(cand.vertices.astype(np.float32).astype(np.float64), cand.faces, process=False)
        np.testing.assert_array_equal(cand32.vertices[locked], src32.vertices[locked])

        # Independent coherence & dihedral verification (Float64 & Float32).
        for m_before, m_after in ((mesh, cand), (src32, cand32)):
            coh_b = rq.compute_mesh_coherence(m_before, cohorts)
            coh_a = rq.compute_mesh_coherence(m_after, cohorts)
            dih = rq.compute_dihedral_stability(m_before, m_after, cohorts)
            f32_floor = rq.float32_roundtrip_floor(cand)

            self.assertLess(coh_a['core']['quadratic_plane_fit_residual_rms'], coh_b['core']['quadratic_plane_fit_residual_rms'])
            self.assertLess(coh_a['eligible']['quadratic_plane_fit_residual_rms'], coh_b['eligible']['quadratic_plane_fit_residual_rms'])
            self.assertLess(coh_a['core']['cotangent_laplacian_roughness'], coh_b['core']['cotangent_laplacian_roughness'])
            self.assertLess(coh_a['eligible']['cotangent_laplacian_roughness'], coh_b['eligible']['cotangent_laplacian_roughness'])
            self.assertLessEqual(coh_a['core']['normal_residual_rms'], coh_b['core']['normal_residual_rms'] - f32_floor)
            self.assertLessEqual(coh_a['collar']['normal_residual_rms'], coh_b['collar']['normal_residual_rms'] + f32_floor)
            self.assertLessEqual(dih['core']['p95'], 2.0)
            self.assertLessEqual(dih['core']['max'], 10.0)
            self.assertLessEqual(dih['collar']['max'], 10.0)

        # Sharp step/ridge preserved where detail_boost_confidence is high, while smooth bumpy patch moves more.
        pts = np.asarray(mesh.vertices, dtype=np.float64)
        cand_pts = np.asarray(cand.vertices, dtype=np.float64)
        ridge_left = (pts[:, 0] > 0.06) & (pts[:, 0] < 0.11) & (np.abs(pts[:, 1]) < 0.25)
        ridge_right = (pts[:, 0] > 0.17) & (pts[:, 0] < 0.22) & (np.abs(pts[:, 1]) < 0.25)
        step_src = float(pts[ridge_right, 2].mean() - pts[ridge_left, 2].mean())
        step_cand = float(cand_pts[ridge_right, 2].mean() - cand_pts[ridge_left, 2].mean())
        self.assertGreater(step_cand, 0.95 * step_src)

        disp = np.linalg.norm(cand_pts - pts, axis=1)
        bumpy_smooth_mask = (weights > 0.8) & (ref_conf['smooth_redraw_confidence'] > 0.7) & (pts[:, 0] < 0.0)
        detail_mask = (weights > 0.5) & (ref_conf['detail_boost_confidence'] > 0.2)
        self.assertTrue(bumpy_smooth_mask.any() and detail_mask.any())
        smooth_rms = float(np.sqrt(np.mean(disp[bumpy_smooth_mask] ** 2)))
        detail_rms = float(np.sqrt(np.mean(disp[detail_mask] ** 2)))
        self.assertGreater(smooth_rms, 1e-4)
        self.assertLess(detail_rms, smooth_rms * 0.5)

        # Float32 & Float64 orientation_path, separation_guard, and exact path_clearance_v3.both pass.
        self.assertTrue(organic_v3.orientation_path(mesh, cand)['passed'])
        self.assertTrue(organic_v3.orientation_path(src32, cand32)['passed'])
        self.assertTrue(separation_guard(mesh, cand, swept_axes=True)['passed'])
        stage5j_prof = json.loads(STAGE5J_PROFILE_PATH.read_text(encoding='utf-8'))
        clr = path_clr.both(mesh, cand, stage5j_prof)
        self.assertTrue(clr['passed'])

        # Scale invariance across 0.01x and 100.0x.
        q_red_ref = rec['bump_reduction']['core']['quadratic_residual_reduction']
        self.assertGreater(q_red_ref, 0.02)
        for scale in (0.01, 100.0):
            m_s, b_s, bind_s, ann_s, rc_s, prof_s = _make_bumpy_curved_sheet(scale=scale, n=25)
            _, rec_s = gr.propose_reference_artist_redraw(m_s, b_s, bind_s, ann_s, rc_s, prof_s)
            self.assertEqual(rec_s['choice'], 'proposal')
            self.assertAlmostEqual(rec_s['maximum_movement_extent_fraction'], max_frac, delta=1e-4)
            self.assertAlmostEqual(rec_s['bump_reduction']['core']['quadratic_residual_reduction'], q_red_ref, places=4)

        # Tampered ref_confidence (even with view_count stripped) must be rejected.
        forged_rc = deepcopy(ref_conf)
        forged_rc.pop('view_count', None)
        forged_rc['smooth_redraw_confidence'][0] = 0.99
        with self.assertRaises(ValueError):
            gr.propose_reference_artist_redraw(mesh, bundle, binding, ann, forged_rc, profile)

        def _cancel():
            raise InterruptedError('cancelled')

        with self.assertRaises(InterruptedError):
            gr.propose_reference_artist_redraw(mesh, bundle, binding, ann, ref_conf, profile, check_cancel=_cancel)

    def test_sliver_safe_baseline_and_edit_session_contract(self) -> None:
        if not (subdivision.ROOT / 'output/experiments/surface-rebuild-build/Release/genie-subdivision.exe').is_file():
            self.skipTest('native evaluator absent')

        # Build a fast single-patch closed curved slab (is_volume=True for synchronized_edit_v3.qualify).
        n = 21
        xs = np.linspace(-1.0, 1.0, n)
        ys = np.linspace(-1.0, 1.0, n)
        gx, gy = np.meshgrid(xs, ys, indexing='ij')
        top_z = 0.12 * gx + 0.08 * gy + 0.025 * gx * gy
        top_pts = np.stack([gx.ravel(), gy.ravel(), top_z.ravel()], axis=1)
        top_pts[:, 2] += np.random.default_rng(73139).normal(0.0, 1e-5, len(top_pts))
        bot_pts = np.stack([gx.ravel(), gy.ravel(), np.full(n * n, -0.5, dtype=np.float64)], axis=1)
        pts = np.vstack([top_pts, bot_pts])
        top_faces = _make_grid_faces(n)
        bot_faces = top_faces[:, [0, 2, 1]] + (n * n)
        ring = (
            [(i, 0) for i in range(n - 1)]
            + [(n - 1, j) for j in range(n - 1)]
            + [(i, n - 1) for i in range(n - 1, 0, -1)]
            + [(0, j) for j in range(n - 1, 0, -1)]
        )
        side_faces = []
        for idx in range(len(ring)):
            i0, j0 = ring[idx]
            i1, j1 = ring[(idx + 1) % len(ring)]
            ut, vt = i0 * n + j0, i1 * n + j1
            ub, vb = ut + n * n, vt + n * n
            side_faces.append([ut, ub, vt])
            side_faces.append([vt, ub, vb])
        faces = np.vstack([top_faces, bot_faces, np.asarray(side_faces, dtype=np.int64)])
        source = trimesh.Trimesh(pts, faces, process=False)
        self.assertTrue(source.is_volume)

        allowed_mask = np.zeros(len(pts), dtype=bool)
        for i in range(1, n - 1):
            for j in range(1, n - 1):
                if abs(xs[i]) < 0.85 and abs(ys[j]) < 0.85:
                    allowed_mask[i * n + j] = True
        allowed = sorted(np.flatnonzero(allowed_mask).tolist())
        protected = sorted(np.flatnonzero(~allowed_mask).tolist())
        bundle, binding = _build_minimal_intent(source, protected)
        ann = organic_v3.annotation(source, allowed, protected, provenance='synthetic-sliver-safe-slab')

        pp = json.loads(Path('docs/agent/SURFACE_V3_STAGE4_PROFILE.json').read_text(encoding='utf-8'))
        pp = deepcopy(pp)
        pp['selection']['minimum_core'] = 16
        rp = deepcopy(json.loads(Path('docs/agent/SURFACE_V3_STAGE5_PROFILE.json').read_text(encoding='utf-8')))
        rp['ridge'] = 0.001
        ap = json.loads(Path('docs/agent/SURFACE_V3_STAGE5G_PROFILE.json').read_text(encoding='utf-8'))
        atlas_prof = json.loads(Path('docs/agent/SURFACE_V3_STAGE5E_PROFILE.json').read_text(encoding='utf-8'))
        hp = json.loads(STAGE5H_PROFILE_PATH.read_text(encoding='utf-8'))
        ep = json.loads(STAGE5I_PROFILE_PATH.read_text(encoding='utf-8'))
        cp = json.loads(STAGE5J_PROFILE_PATH.read_text(encoding='utf-8'))

        plan = [{'id': 'top-cap', 'allowed_vertices': allowed, 'frame': np.eye(4).tolist(), 'failure': None}]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rest = parent_api.build_rest(
                source, bundle, binding, ann, pp, plan, rp, ap, atlas_prof, hp, root / 'rest'
            )
            _, rest_parent_mesh, _ = parent_api.author(rest, source, bundle, binding, root / 'author')
            layout = organic_v3.plan(source, bundle, binding, ann, pp)

            base_mesh, parent_atlas, rec = gr.propose_sliver_safe_baseline(
                source,
                bundle,
                binding,
                ann,
                rest,
                rest_parent_mesh,
                layout,
                pp,
                ep,
                clearance_profile=cp,
            )
            self.assertEqual(rec['schema'], gr.SCHEMA_CANDIDATE_A)
            self.assertEqual(rec['choice'], 'proposal')
            self.assertTrue(rec['regularization']['passed'])
            self.assertTrue(rec['clearance']['passed'])
            self.assertFalse(rec['edited_detail_v3_direct_session_compatible'])
            self.assertTrue(rec['sliver_safe_session_compatible'])
            self.assertEqual(rec['host_ram_reserve_bytes'], 0)
            np.testing.assert_array_equal(base_mesh.vertices[layout['weights'] == 0], source.vertices[layout['weights'] == 0])

            with gr.SliverSafeEditSession(parent_atlas, source, bundle, binding, ep, root / 'sess') as sess:
                np.testing.assert_array_equal(sess.base_mesh.vertices, base_mesh.vertices)
                tokens = {'expected_parent_sha256': sess.parent_sha256, 'expected_revision': 0}

                id_val, id_mesh, id_rep = sess.author({'kind': 'identity'}, root / 'op-id', **tokens)
                self.assertTrue(id_rep['rest_exact'])
                self.assertEqual(id_rep['host_ram_reserve_bytes'], 0)
                q_id = sync_edit.qualify(sess, id_val, id_mesh, root / 'qual-id', clearance_profile=cp, **tokens)
                self.assertTrue(q_id['structurally_qualified'])

                extent = float(max(source.extents))
                tr_op = {'kind': 'translate', 'vector': [extent * 1e-4, 0.0, 0.0]}
                tr_val, tr_mesh, _ = sess.author(tr_op, root / 'op-tr', **tokens)
                q_tr = sync_edit.qualify(sess, tr_val, tr_mesh, root / 'qual-tr', clearance_profile=cp, **tokens)
                self.assertTrue(q_tr['structurally_qualified'])

                sess.save(root / 'edit-tr.json', tr_val, **tokens)
                with gr.SliverSafeEditSession(parent_atlas, source, bundle, binding, ep, root / 'fresh') as fresh:
                    loaded = fresh.load(root / 'edit-tr.json', **tokens)
                    replayed, _ = fresh.restore(loaded, root / 'replay-tr', **tokens)
                    np.testing.assert_array_equal(replayed.vertices, tr_mesh.vertices)
                self.assertTrue(fresh.closed)
                self.assertIsNone(fresh._base_mesh)
                with self.assertRaisesRegex(ValueError, 'closed'):
                    fresh.restore(tr_val, root / 'after-close', **tokens)

                # Reject stale parent SHA and tampered result_sha256.
                with self.assertRaisesRegex(ValueError, 'parent/revision token'):
                    sess.author({'kind': 'identity'}, root / 'bad-token', expected_parent_sha256='0' * 64, expected_revision=0)
                bad_res = deepcopy(tr_val)
                bad_res['result_sha256'] = '0' * 64
                with self.assertRaisesRegex(ValueError, 'result hash mismatch'):
                    sess.restore(bad_res, root / 'bad-res', **tokens)

    def test_stage5kr_declaration_and_ram_policy_audit(self) -> None:
        profile = json.loads(STAGE5KR_PROFILE_PATH.read_text(encoding='utf-8'))
        self.assertEqual(profile['schema'], 'genie3d.surface.stage5kr.profile.v1')
        self.assertEqual(profile['version'], 1)
        self.assertEqual(profile['host_ram_reserve_bytes'], 0)
        self.assertFalse(profile['ram_policy']['allow_arbitrary_ram_guard'])
        self.assertEqual(profile['ram_policy']['host_ram_reserve_bytes'], 0)
        self.assertEqual(
            (
                profile['cohorts']['primary']['panda-body']['counts']['core_vertices'],
                profile['cohorts']['primary']['panda-body']['counts']['collar_vertices'],
                profile['cohorts']['primary']['panda-body']['counts']['eligible_vertices'],
            ),
            (6418, 1927, 8345),
        )
        self.assertEqual(
            (
                profile['cohorts']['primary']['car-hood']['counts']['core_vertices'],
                profile['cohorts']['primary']['car-hood']['counts']['collar_vertices'],
                profile['cohorts']['primary']['car-hood']['counts']['eligible_vertices'],
            ),
            (1719, 588, 2307),
        )
        self.assertEqual(
            profile['candidates']['reference_artist_redraw']['parameters']['maximum_movement_extent_fraction'],
            0.008,
        )

        decl_ckpt = json.loads((STAGE5KR_CHECKPOINT_DIR / 'declaration-checkpoint.json').read_text(encoding='utf-8'))
        start_state = json.loads((STAGE5KR_CHECKPOINT_DIR / 'starting-state.json').read_text(encoding='utf-8'))
        self.assertEqual(decl_ckpt['host_ram_reserve_bytes'], 0)
        self.assertEqual(start_state['policy']['host_ram_reserve_bytes'], 0)
        decl_commit = decl_ckpt['commit']
        for rel, spec in decl_ckpt['owned_declaration_files'].items():
            if rel == 'docs/agent/tasks/2026-11-16-surface-v3-stage5kr.md':
                # Live task checklist is updated in later milestones; verify frozen declaration snapshot in git commit.
                raw_blob = subprocess.check_output(['git', '-C', str(ROOT), 'cat-file', '-p', f'{decl_commit}:{rel}'])
                crlf_blob = raw_blob.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
                actual_shas = {
                    hashlib.sha256(raw_blob).hexdigest(),
                    hashlib.sha256(crlf_blob).hexdigest(),
                }
                self.assertIn(spec['sha256'], actual_shas, f'Declaration snapshot SHA mismatch on {rel}')
            else:
                actual = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
                self.assertEqual(actual, spec['sha256'], f'SHA mismatch on {rel}')

        for mod_rel in (
            'genie3d_api/surfaces/reference_confidence_v3.py',
            'genie3d_api/surfaces/guided_redraw_v3.py',
        ):
            _assert_no_ram_guards_in_module(self, mod_rel)

        # Zero reported host RAM must not alter reference confidence or guided redraw output.
        mesh, bundle, binding, ann, ref_conf, profile_b = _make_bumpy_curved_sheet(scale=1.0, n=25)
        cand_ref, rec_ref = gr.propose_reference_artist_redraw(mesh, bundle, binding, ann, ref_conf, profile_b)
        with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
            rc_zero = rc.from_single_image(
                mesh,
                np.full((64, 64, 4), [180, 180, 180, 255], dtype=np.uint8),
                look_at_camera(np.array([0.0, 0.0, 2.2]), np.array([0.0, 0.0, 0.0]), 64, 64, fov=35.0),
            )
            cand_zero, rec_zero = gr.propose_reference_artist_redraw(mesh, bundle, binding, ann, ref_conf, profile_b)
        self.assertEqual(rc_zero['host_ram_reserve_bytes'], 0)
        self.assertEqual(rec_zero['candidate_sha256'], rec_ref['candidate_sha256'])
        np.testing.assert_array_equal(cand_zero.vertices, cand_ref.vertices)

        # Actual MemoryError propagates cleanly from both modules.
        with patch.object(rc, 'render_buffers', side_effect=MemoryError('oom')):
            with self.assertRaises(MemoryError):
                rc.from_single_image(
                    mesh,
                    np.full((64, 64, 4), [180, 180, 180, 255], dtype=np.uint8),
                    look_at_camera(np.array([0.0, 0.0, 2.2]), np.array([0.0, 0.0, 0.0]), 64, 64, fov=35.0),
                )
        with patch.object(gr, '_sobolev_nehab_solve', side_effect=MemoryError('oom')):
            with self.assertRaises(MemoryError):
                gr.propose_reference_artist_redraw(mesh, bundle, binding, ann, ref_conf, profile_b)


if __name__ == '__main__':
    unittest.main()
