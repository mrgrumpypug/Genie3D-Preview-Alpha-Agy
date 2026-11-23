"""Unit tests for Stage F2 Unified 2D+3D Semantic Part & Element Graph v3 and Stage F1-F2 policy."""
from __future__ import annotations

import ast
from copy import deepcopy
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
import trimesh

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from genie3d_api.fusion_evidence import EvidenceBundle, render_depth
from genie3d_api.materials.mio_library import SEMANTIC_MATERIAL_SPECS
from genie3d_api.materials.observations import MaterialCamera, look_at_camera, render_buffers
from genie3d_api.surfaces import semantic_parts_v3 as sp
from genie3d_api.surfaces.document import load_mesh

PROFILE_F1F2_PATH = ROOT / 'docs/agent/SURFACE_V3_STAGE_F1F2_PROFILE.json'
PROFILE_STAGE5K_PATH = ROOT / 'docs/agent/SURFACE_V3_STAGE5K_PROFILE.json'
CHECKPOINT_DIR = ROOT / 'output/verification/fusion-semantic-f1f2-20261117-checkpoint'

REQUIRED_SIX_FUNCTION_FIELDS = {
    'geometry_autocorrect': (
        'role',
        'smooth_weight',
        'redraw_weight',
        'suppress_through_glass_interior',
        'preserve_creases',
    ),
    'photogrammetry_fusion': (
        'matchable',
        'epipolar_weight',
        'is_transparent_or_specular',
        'silhouette_priority',
    ),
    'material_painting': (
        'material_class',
        'roughness_hint',
        'metallic_hint',
        'transmission_hint',
    ),
    'model_segmentation': (
        'part_id',
        'parent_id',
        'instance_index',
        'category',
        'vertex_count',
        'face_count',
        'vertex_indices',
        'is_interior_artifact',
    ),
    'cad_capabilities': (
        'primitive_type',
        'fit_params',
        'symmetry_pair_id',
    ),
    'rigging': (
        'joint_name',
        'parent_joint',
        'dof_type',
        'pivot_3d',
        'axis_3d',
    ),
}

ALLOWED_MATERIAL_CLASSES = frozenset({
    'glass',
    'painted_metal',
    'metal',
    'rubber',
    'plastic',
    'emissive_glass',
    'fur',
    'matte_fur',
    'fabric',
    'wood',
    'skin',
    'unknown',
})


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_real_asset(name: str) -> tuple[trimesh.Trimesh, Image.Image, MaterialCamera, dict]:
    """Load frozen benchmark asset (`car` or `panda`) and verify immutable on-disk SHA-256."""
    profile = json.loads(PROFILE_F1F2_PATH.read_text(encoding='utf-8'))
    spec = profile['bindings']['real_objects'][name]
    glb_path = ROOT / spec['original_glb']['path']
    png_path = ROOT / spec['input_png']['path']
    cam_path = ROOT / spec['camera_json']['path']
    if _sha256_file(glb_path) != spec['original_glb']['sha256']:
        raise AssertionError(f'Frozen asset {name} original.glb SHA mismatch')
    mesh = load_mesh(glb_path.read_bytes())
    rgba = Image.open(png_path).convert('RGBA')
    cam = MaterialCamera.from_dict(json.loads(cam_path.read_text(encoding='utf-8')))
    return mesh, rgba, cam, spec


def _make_synthetic_mesh_and_view() -> tuple[trimesh.Trimesh, np.ndarray, MaterialCamera]:
    """Build a fast synthetic icosphere with distinct color regions and calibrated front camera."""
    mesh = trimesh.creation.icosphere(subdivisions=3, radius=0.5)
    cam = look_at_camera(
        np.array([0.0, 0.0, 2.2], dtype=np.float64),
        np.array([0.0, 0.0, 0.0], dtype=np.float64),
        128,
        128,
        fov=35.0,
        source_id='synth-front',
    )
    depth, fids, bary = render_buffers(mesh, cam)
    vis = (fids >= 0) & (depth > 0.0)
    rgba = np.zeros((128, 128, 4), dtype=np.uint8)
    ys, xs = np.nonzero(vis)
    tris = mesh.faces[fids[ys, xs]]
    hits = (mesh.vertices[tris] * bary[ys, xs, :, None]).sum(axis=1)
    cols = np.full((len(ys), 3), [175, 175, 180], dtype=np.uint8)
    cols[hits[:, 1] > 0.20] = [140, 95, 55]
    rgba[ys, xs, :3] = cols
    rgba[ys, xs, 3] = 255
    return mesh, rgba, cam


def _assert_six_function_specs(testcase: unittest.TestCase, graph: dict) -> None:
    """Assert every part carries valid 6-function specs and top-level function_bindings."""
    testcase.assertEqual(graph['schema'], sp.SCHEMA)
    testcase.assertEqual(graph['version'], sp.VERSION)
    testcase.assertEqual(graph['host_ram_reserve_bytes'], 0)
    testcase.assertIsInstance(graph.get('function_bindings'), dict)
    for key in sp.APP_FUNCTION_KEYS:
        testcase.assertIn(key, graph['function_bindings'])

    parts = graph['parts']
    testcase.assertGreater(len(parts), 0)
    n_verts = int(graph['vertex_count'])
    for part in parts:
        pid = part['part_id']
        for fn_key, req_fields in REQUIRED_SIX_FUNCTION_FIELDS.items():
            testcase.assertIn(fn_key, part, f'{pid} missing {fn_key}')
            spec = part[fn_key]
            testcase.assertIsInstance(spec, dict)
            for field in req_fields:
                testcase.assertIn(field, spec, f'{pid}.{fn_key} missing {field}')

        mp = part['material_painting']
        testcase.assertIn(mp['material_class'], ALLOWED_MATERIAL_CLASSES)
        testcase.assertIn(mp['mio_class'], SEMANTIC_MATERIAL_SPECS)
        testcase.assertGreaterEqual(mp['roughness_hint'], 0.0)
        testcase.assertLessEqual(mp['roughness_hint'], 1.0)
        testcase.assertGreaterEqual(mp['metallic_hint'], 0.0)
        testcase.assertLessEqual(mp['metallic_hint'], 1.0)
        testcase.assertGreaterEqual(mp['transmission_hint'], 0.0)
        testcase.assertLessEqual(mp['transmission_hint'], 1.0)

        ms = part['model_segmentation']
        testcase.assertEqual(ms['part_id'], pid)
        testcase.assertEqual(len(ms['vertex_indices']), ms['vertex_count'])
        if ms['vertex_indices']:
            testcase.assertGreaterEqual(min(ms['vertex_indices']), 0)
            testcase.assertLess(max(ms['vertex_indices']), n_verts)

        rg = part['rigging']
        testcase.assertTrue(isinstance(rg['joint_name'], str) and len(rg['joint_name']) > 0)
        testcase.assertEqual(len(rg['pivot_3d']), 3)
        testcase.assertEqual(len(rg['axis_3d']), 3)
        testcase.assertTrue(np.all(np.isfinite(rg['pivot_3d'])))
        testcase.assertTrue(np.all(np.isfinite(rg['axis_3d'])))
        testcase.assertAlmostEqual(float(np.linalg.norm(rg['axis_3d'])), 1.0, places=5)


class SemanticPartsV3Tests(unittest.TestCase):
    """Comprehensive verification for Stage F2 semantic_parts_v3 and Stage F1-F2 contracts."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._car_mesh, cls._car_rgba, cls._car_cam, cls._car_spec = _load_real_asset('car')
        cls._car_graph = sp.build_semantic_part_graph(cls._car_mesh, cls._car_rgba, cls._car_cam)

        cls._panda_mesh, cls._panda_rgba, cls._panda_cam, cls._panda_spec = _load_real_asset('panda')
        cls._panda_graph = sp.build_semantic_part_graph(cls._panda_mesh, cls._panda_rgba, cls._panda_cam)

    def test_schema_ram_policy_ast_and_declaration_audit(self) -> None:
        self.assertEqual(sp.SCHEMA, 'genie.semantic-part-graph-v3')
        self.assertEqual(sp.VERSION, 1)
        self.assertEqual(sp.HOST_RAM_RESERVE_BYTES, 0)

        mod_path = ROOT / 'genie3d_api/surfaces/semantic_parts_v3.py'
        source = mod_path.read_text(encoding='utf-8')
        tree = ast.parse(source, filename=str(mod_path))
        imported = set()
        attrs = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(a.name.split('.')[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split('.')[0])
            elif isinstance(node, ast.Attribute):
                attrs.add(node.attr)
        self.assertNotIn('psutil', imported)
        for forbidden in ('virtual_memory', 'swap_memory', 'avail_ram', 'available_ram'):
            self.assertNotIn(forbidden, attrs)
        self.assertIn('HOST_RAM_RESERVE_BYTES = 0', source)
        self.assertNotIn('surface-image-benchmark-20261107-a', source)
        self.assertNotIn('original.glb', source)

        # Profile, starting state, and declaration checkpoint integrity
        prof_f1f2 = json.loads(PROFILE_F1F2_PATH.read_text(encoding='utf-8'))
        prof_5k = json.loads(PROFILE_STAGE5K_PATH.read_text(encoding='utf-8'))
        self.assertEqual(prof_f1f2['schema'], 'genie3d.surface.stage_f1f2.profile.v1')
        self.assertEqual(prof_f1f2['host_ram_reserve_bytes'], 0)
        self.assertEqual(prof_f1f2['ram_policy']['host_ram_reserve_bytes'], 0)
        self.assertFalse(prof_f1f2['ram_policy']['allow_arbitrary_ram_guard'])
        self.assertEqual(prof_f1f2['bindings']['real_objects'], prof_5k['bindings']['real_objects'])

        start_state = json.loads((CHECKPOINT_DIR / 'starting-state.json').read_text(encoding='utf-8'))
        decl_ckpt = json.loads((CHECKPOINT_DIR / 'declaration-checkpoint.json').read_text(encoding='utf-8'))
        self.assertEqual(start_state['policy']['host_ram_reserve_bytes'], 0)
        self.assertEqual(decl_ckpt['host_ram_reserve_bytes'], 0)

        decl_commit = decl_ckpt['commit']
        for rel, spec in decl_ckpt['owned_declaration_files'].items():
            if rel == 'docs/agent/tasks/2026-11-17-fusion-and-semantic-parts-f1f2.md':
                raw_blob = subprocess.check_output(['git', '-C', str(ROOT), 'cat-file', '-p', f'{decl_commit}:{rel}'])
                crlf_blob = raw_blob.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
                self.assertIn(spec['sha256'], {_sha256_file_bytes(raw_blob), _sha256_file_bytes(crlf_blob)})
            else:
                self.assertEqual(_sha256_file(ROOT / rel), spec['sha256'])

        # Zero reported available RAM must not alter output; real MemoryError must propagate.
        mesh, rgba, cam = _make_synthetic_mesh_and_view()
        g_ref = sp.build_semantic_part_graph(mesh, rgba, cam)
        with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
            g_zero = sp.build_semantic_part_graph(mesh, rgba, cam)
        self.assertEqual(g_zero['graph_sha256'], g_ref['graph_sha256'])
        self.assertEqual(g_zero['host_ram_reserve_bytes'], 0)

        with patch.object(sp, 'render_buffers', side_effect=MemoryError('oom')):
            with self.assertRaises(MemoryError):
                sp.build_semantic_part_graph(mesh, rgba, cam)

    def test_determinism_validation_and_cancellation(self) -> None:
        mesh, rgba, cam = _make_synthetic_mesh_and_view()
        orig_v = mesh.vertices.copy()
        orig_f = mesh.faces.copy()
        orig_rgba = rgba.copy()

        g1 = sp.build_semantic_part_graph(mesh, rgba, cam)
        g2 = sp.build_semantic_part_graph(mesh, rgba, cam)
        self.assertEqual(g1['graph_sha256'], g2['graph_sha256'])
        self.assertEqual(g1['source_sha256'], g2['source_sha256'])
        np.testing.assert_array_equal(mesh.vertices, orig_v)
        np.testing.assert_array_equal(mesh.faces, orig_f)
        np.testing.assert_array_equal(rgba, orig_rgba)

        sp.validate_semantic_part_graph(g1, mesh)
        _assert_six_function_specs(self, g1)
        json.dumps(g1, allow_nan=False)

        summary = sp.to_json_summary(g1)
        self.assertEqual(json.loads(json.dumps(summary, allow_nan=False)), summary)
        self.assertEqual(summary['graph_sha256'], g1['graph_sha256'])
        self.assertEqual(summary['host_ram_reserve_bytes'], 0)

        # Geometry-only fallback mode
        g_geom = sp.build_semantic_part_graph(mesh)
        self.assertEqual(g_geom['mode'], 'geometry_only')
        sp.validate_semantic_part_graph(g_geom, mesh)
        _assert_six_function_specs(self, g_geom)

        # Validation rejects tampered SHA, non-zero RAM reserve, wrong mesh, and non-zero glass epipolar weight.
        bad_sha = deepcopy(g1)
        bad_sha['graph_sha256'] = ('0' if g1['graph_sha256'][0] != '0' else '1') + g1['graph_sha256'][1:]
        with self.assertRaises(ValueError):
            sp.validate_semantic_part_graph(bad_sha, mesh)

        bad_ram = deepcopy(g1)
        bad_ram['host_ram_reserve_bytes'] = 4096
        with self.assertRaises(ValueError):
            sp.validate_semantic_part_graph(bad_ram, mesh)

        bad_mesh = mesh.copy()
        bad_mesh.vertices[0, 0] += 1e-3
        with self.assertRaises(ValueError):
            sp.validate_semantic_part_graph(g1, bad_mesh)

        bad_ws = deepcopy(self._car_graph)
        bad_ws['parts_by_id']['windshield']['photogrammetry_fusion']['epipolar_weight'] = 0.5
        for p in bad_ws['parts']:
            if p['part_id'] == 'windshield':
                p['photogrammetry_fusion']['epipolar_weight'] = 0.5
        with self.assertRaises(ValueError):
            sp.validate_semantic_part_graph(bad_ws, self._car_mesh)

        def _cancel() -> None:
            raise InterruptedError('user cancelled')

        with self.assertRaises(InterruptedError):
            sp.build_semantic_part_graph(mesh, rgba, cam, check_cancel=_cancel)
        with self.assertRaises(InterruptedError):
            sp.apply_semantic_redraw(mesh, g1, check_cancel=_cancel)

    def test_car_six_functions_and_determinism(self) -> None:
        g = self._car_graph
        sp.validate_semantic_part_graph(g, self._car_mesh)
        _assert_six_function_specs(self, g)
        self.assertEqual(g['subject_domain'], 'vehicle_hard_surface')
        self.assertEqual(g['mode'], 'single_view')

        # Determinism check on real car asset
        g_repeat = sp.build_semantic_part_graph(self._car_mesh, self._car_rgba, self._car_cam)
        self.assertEqual(g['graph_sha256'], g_repeat['graph_sha256'])

        # Core vehicle parts present
        part_ids = set(g['parts_by_id'])
        for expected in ('windshield', 'rearview_mirror_blister', 'wipers', 'hood', 'front_bumper', 'grille', 'license_plate', 'roof', 'body_shell'):
            self.assertIn(expected, part_ids)
        wheel_parts = [pid for pid in part_ids if 'wheel' in pid]
        self.assertEqual(len(wheel_parts), 4)

    def test_car_windshield_and_rearview_mirror_blister_removal(self) -> None:
        g = self._car_graph
        car_glb_path = ROOT / self._car_spec['original_glb']['path']
        glb_sha_before = _sha256_file(car_glb_path)
        orig_verts = self._car_mesh.vertices.copy()
        orig_faces = self._car_mesh.faces.copy()

        ws = g['parts_by_id']['windshield']
        blister = g['parts_by_id']['rearview_mirror_blister']
        wipers = g['parts_by_id']['wipers']

        self.assertEqual(ws['material_painting']['material_class'], 'glass')
        self.assertEqual(ws['photogrammetry_fusion']['epipolar_weight'], 0.0)
        self.assertTrue(ws['photogrammetry_fusion']['is_transparent_or_specular'])
        self.assertFalse(ws['photogrammetry_fusion']['matchable'])

        self.assertTrue(blister['model_segmentation']['is_interior_artifact'])
        self.assertGreater(blister['model_segmentation']['vertex_count'], 0)
        self.assertTrue(blister['geometry_autocorrect']['suppress_through_glass_interior'])
        self.assertEqual(blister['photogrammetry_fusion']['epipolar_weight'], 0.0)

        self.assertEqual(wipers['geometry_autocorrect']['redraw_weight'], 0.0)
        self.assertTrue(wipers['geometry_autocorrect']['preserve_creases'])

        epi_arr = sp.build_epipolar_weight_array(g)
        self.assertEqual(float(epi_arr[sp.get_part_vertex_mask(g, 'windshield')].max()), 0.0)
        self.assertEqual(float(epi_arr[sp.get_part_vertex_mask(g, 'rearview_mirror_blister')].max()), 0.0)

        displaced_ws, diag_ws = sp.apply_semantic_redraw(self._car_mesh, g, target='windshield')
        cand_mesh, diag_all = sp.apply_semantic_redraw_mesh(self._car_mesh, g, target='all')
        self.assertEqual(len(cand_mesh.vertices), len(orig_verts))

        # Source mesh & disk original.glb stay untouched.
        np.testing.assert_array_equal(self._car_mesh.vertices, orig_verts)
        np.testing.assert_array_equal(self._car_mesh.faces, orig_faces)
        self.assertEqual(_sha256_file(car_glb_path), glb_sha_before)

        # Deterministic repeat redraw
        displaced_ws_2, diag_ws_2 = sp.apply_semantic_redraw(self._car_mesh, g, target='windshield')
        np.testing.assert_array_equal(displaced_ws, displaced_ws_2)
        self.assertEqual(diag_ws['candidate_sha256'], diag_ws_2['candidate_sha256'])

        wb = diag_ws['windshield_blister']
        self.assertGreater(wb['blister_vertex_count'], 0)
        self.assertGreater(wb['peak_before'], 0.0)
        self.assertGreater(wb['rms_before'], 0.0)
        self.assertGreaterEqual(wb['peak_reduction_fraction'], 0.75)
        self.assertGreaterEqual(wb['rms_reduction_fraction'], 0.75)
        self.assertEqual(wb['wipers_max_displacement'], 0.0)
        self.assertEqual(wb['a_pillars_max_displacement'], 0.0)

        # Independent sheet residual recomputation matches reported blister reduction
        ws_diag = g['diagnostics']['windshield_blister']
        c0 = np.asarray(ws_diag['sheet_origin'], dtype=np.float64)
        n0 = np.asarray(ws_diag['sheet_normal'], dtype=np.float64)
        u_ax = np.asarray(ws_diag['sheet_u_axis'], dtype=np.float64)
        v_ax = np.asarray(ws_diag['sheet_v_axis'], dtype=np.float64)
        coef = np.asarray(ws_diag['sheet_coeffs'], dtype=np.float64)
        b_ids = np.asarray(blister['model_segmentation']['vertex_indices'], dtype=np.int64)
        for arr, exp_rms in ((orig_verts[b_ids], wb['rms_before']), (displaced_ws[b_ids], wb['rms_after'])):
            rel = arr - c0
            cu, cv_c, cn = rel @ u_ax, rel @ v_ax, rel @ n0
            A = np.column_stack([np.ones_like(cu), cu, cv_c, cu * cu, cu * cv_c, cv_c * cv_c, cu * cu * cu, (cu * cu) * cv_c])
            res = cn - A @ coef
            self.assertAlmostEqual(float(np.sqrt(np.mean(res * res))), exp_rms, places=10)
        self.assertGreater(diag_all['moved_vertex_count'], wb['blister_vertex_count'])

    def test_car_four_distinct_circular_headlights_separation_and_sizing(self) -> None:
        g = self._car_graph
        req_lamps = (
            'headlight_outer_left',
            'headlight_inner_left',
            'headlight_inner_right',
            'headlight_outer_right',
        )
        seen_indices: set[int] = set()
        for pid in req_lamps:
            self.assertIn(pid, g['parts_by_id'])
            lamp = g['parts_by_id'][pid]
            self.assertEqual(lamp['material_painting']['material_class'], 'emissive_glass')
            self.assertEqual(lamp['cad_capabilities']['primitive_type'], 'analytic_cylinder_lens')
            self.assertGreater(lamp['model_segmentation']['vertex_count'], 0)
            v_ids = set(lamp['model_segmentation']['vertex_indices'])
            self.assertFalse(seen_indices & v_ids, f'Overlapping headlight vertices on {pid}')
            seen_indices |= v_ids

        self.assertEqual(g['parts_by_id']['headlight_outer_left']['cad_capabilities']['symmetry_pair_id'], 'headlight_outer_right')
        self.assertEqual(g['parts_by_id']['headlight_inner_left']['cad_capabilities']['symmetry_pair_id'], 'headlight_inner_right')

        displaced_hl, diag_hl = sp.apply_semantic_redraw(self._car_mesh, g, target='headlights')
        hl = diag_hl['headlights_4']
        self.assertEqual(hl['detected_count'], 4)
        self.assertEqual([L['part_id'] for L in hl['per_lamp']], list(req_lamps))

        for L in hl['per_lamp']:
            self.assertGreater(L['r_ref_2d'], 0.0)
            self.assertGreater(L['r_ref_3d'], 0.0)
            self.assertGreater(L['r_mesh_3d'], 0.0)
            self.assertGreater(L['mesh_to_ref_ratio'], 1.0)
            err_before = abs(L['r_mesh_3d'] - L['r_ref_3d'])
            err_after = abs(L['r_mesh_3d_after'] - L['r_ref_3d'])
            self.assertLess(err_after, err_before)

        self.assertLess(hl['mean_radius_error_after'], hl['mean_radius_error_before'])
        self.assertGreater(hl['radius_error_reduction_fraction'], 0.5)

        for pair_key in ('left_pair', 'right_pair'):
            pv = hl['pair_valleys'][pair_key]
            self.assertLess(pv['dz_mid_after'], pv['dz_mid_before'])
            self.assertLess(pv['dz_mid_after'], 0.0)
            self.assertGreater(pv['valley_deepened'], 0.0)

        # Independent geometry check: vertices at midpoint between left/right pairs move inward along forward axis,
        # while license plate remains untouched.
        pts = np.asarray(self._car_mesh.vertices, dtype=np.float64)
        delta = displaced_hl - pts
        fwd_vec = np.asarray(g['canonical_axes']['forward'], dtype=np.float64)
        lat_vec = np.asarray(g['canonical_axes']['lateral'], dtype=np.float64)
        up_vec = np.asarray(g['canonical_axes']['up'], dtype=np.float64)
        lamps = hl['per_lamp']
        for i0, i1 in ((0, 1), (2, 3)):
            c_mid = 0.5 * (np.asarray(lamps[i0]['center_3d']) + np.asarray(lamps[i1]['center_3d']))
            r_mid = 0.35 * 0.5 * (lamps[i0]['r_ref_3d'] + lamps[i1]['r_ref_3d'])
            d2 = np.hypot((pts - c_mid) @ lat_vec, (pts - c_mid) @ up_vec)
            near = (d2 < r_mid) & ((pts @ fwd_vec) > float(c_mid @ fwd_vec) - 0.05)
            self.assertTrue(near.any())
            self.assertLess(float(np.median(delta[near] @ fwd_vec)), 0.0)

        plate_mask = sp.get_part_vertex_mask(g, 'license_plate')
        self.assertEqual(float(np.linalg.norm(delta[plate_mask], axis=1).max()), 0.0)

    def test_panda_organic_parts_symmetry_contours_and_rigging(self) -> None:
        g = self._panda_graph
        panda_glb_path = ROOT / self._panda_spec['original_glb']['path']
        glb_sha_before = _sha256_file(panda_glb_path)
        orig_verts = self._panda_mesh.vertices.copy()

        sp.validate_semantic_part_graph(g, self._panda_mesh)
        _assert_six_function_specs(self, g)
        self.assertEqual(g['subject_domain'], 'organic_character')

        part_ids = set(g['parts_by_id'])
        for req in ('left_eye', 'right_eye', 'nose_mouth', 'hat_brim_and_crown', 'left_ear', 'right_ear', 'head', 'torso_belly'):
            self.assertIn(req, part_ids)
            self.assertGreater(g['parts_by_id'][req]['model_segmentation']['vertex_count'], 0)

        sym_pairs = {tuple(sorted(pair)) for pair in g['symmetry_pairs']}
        for pair in (('left_eye', 'right_eye'), ('left_ear', 'right_ear'), ('left_arm', 'right_arm'), ('left_leg', 'right_leg')):
            self.assertIn(tuple(sorted(pair)), sym_pairs)
            self.assertEqual(g['parts_by_id'][pair[0]]['cad_capabilities']['symmetry_pair_id'], pair[1])
            self.assertEqual(g['parts_by_id'][pair[1]]['cad_capabilities']['symmetry_pair_id'], pair[0])

        # Protected contour parts keep preserve_creases=True and exact zero redraw displacement.
        displaced, diag = sp.apply_semantic_redraw(self._panda_mesh, g)
        self.assertEqual(_sha256_file(panda_glb_path), glb_sha_before)
        np.testing.assert_array_equal(self._panda_mesh.vertices, orig_verts)
        delta_mag = np.linalg.norm(displaced - orig_verts, axis=1)
        for protected_id in ('hat_brim_and_crown', 'left_eye', 'right_eye', 'nose_mouth'):
            self.assertTrue(g['parts_by_id'][protected_id]['geometry_autocorrect']['preserve_creases'])
            self.assertEqual(float(delta_mag[sp.get_part_vertex_mask(g, protected_id)].max()), 0.0)
        self.assertGreater(diag['moved_vertex_count'], 0)
        self.assertLessEqual(diag['max_displacement_extent_fraction'], 0.0005 + 1e-12)

        # Rigging DOFs and pivots populated meaningfully
        self.assertEqual(g['parts_by_id']['torso_belly']['rigging']['dof_type'], 'fixed')
        self.assertEqual(g['parts_by_id']['head']['rigging']['dof_type'], 'ball_socket')
        self.assertEqual(g['parts_by_id']['hat_brim_and_crown']['rigging']['dof_type'], 'hinge')

    def test_multiview_and_photogrammetry_evidence_api(self) -> None:
        mesh, rgba0, cam0 = _make_synthetic_mesh_and_view()
        cam1 = look_at_camera(
            np.array([0.45, 0.10, 2.15], dtype=np.float64),
            np.array([0.0, 0.0, 0.0], dtype=np.float64),
            128,
            128,
            fov=35.0,
            source_id='synth-right',
        )
        d1, f1, _ = render_buffers(mesh, cam1)
        rgba1 = np.zeros((128, 128, 4), dtype=np.uint8)
        rgba1[f1 >= 0] = [175, 175, 180, 255]

        g_mv = sp.build_semantic_part_graph(
            mesh,
            views=[
                {'rgba': rgba0, 'camera': cam0},
                (rgba1, cam1.to_dict()),
            ],
        )
        self.assertEqual(g_mv['mode'], 'multi_view')
        self.assertEqual(g_mv['view_count'], 2)
        sp.validate_semantic_part_graph(g_mv, mesh)
        _assert_six_function_specs(self, g_mv)

        # Multi-view EvidenceBundle entrypoint with both depth-only and image_paths
        cams = [
            cam0,
            cam1,
            look_at_camera(np.array([-0.45, 0.10, 2.15]), np.array([0.0, 0.0, 0.0]), 128, 128, fov=35.0, source_id='synth-left'),
        ]
        depths = [render_depth(mesh, c.intrinsics, c.world_to_camera, (128, 128)) for c in cams]
        masks = [d > 0.0 for d in depths]
        ev = EvidenceBundle(
            depth=np.stack(depths).astype(np.float32),
            intrinsics=np.stack([c.intrinsics for c in cams]).astype(np.float64),
            extrinsics=np.stack([c.world_to_camera for c in cams]).astype(np.float64),
            confidence=np.stack([np.where(m, 0.9, 0.0) for m in masks]).astype(np.float32),
            masks=np.stack(masks),
            source_ids=[c.source_id for c in cams],
        )
        g_ev = sp.from_photogrammetry_evidence(mesh, ev)
        self.assertEqual(g_ev['mode'], 'multi_view')
        self.assertEqual(g_ev['view_count'], 3)
        self.assertEqual(g_ev['evidence_source_ids'], [c.source_id for c in cams])
        sp.validate_semantic_part_graph(g_ev, mesh)
        _assert_six_function_specs(self, g_ev)

        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for idx, arr in enumerate((rgba0, rgba1, rgba1)):
                p = Path(tmp) / f'view_{idx}.png'
                Image.fromarray(arr, mode='RGBA').save(p)
                paths.append(p)
            g_ev_img = sp.from_photogrammetry_evidence(mesh, ev, image_paths=paths)
            sp.validate_semantic_part_graph(g_ev_img, mesh)
            _assert_six_function_specs(self, g_ev_img)

        def _cancel() -> None:
            raise InterruptedError('cancelled')

        with self.assertRaises(InterruptedError):
            sp.from_photogrammetry_evidence(mesh, ev, check_cancel=_cancel)


def _sha256_file_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


if __name__ == '__main__':
    unittest.main()
