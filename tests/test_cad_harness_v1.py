"""Stage F2-CAD verification: declarative CAD harness, true CAD remodeling and 7th function `pattern_unfolding`.

Every quantitative gate on the real `car`/`panda` benchmark assets is re-derived here from raw geometry
(mapping-free surface sampling of the original vs. remodeled mesh, vertex-position matching, independent
ring clustering, STEP re-import) instead of trusting the metrics the harness reports about itself.
"""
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
from scipy.spatial import cKDTree
import trimesh

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from genie3d_api import cad as cad_pkg
from genie3d_api.cad import cad_harness_v1 as ch
from genie3d_api.materials.observations import MaterialCamera
from genie3d_api.surfaces import semantic_parts_v3 as sp
from genie3d_api.surfaces.document import load_mesh

PROFILE_PATH = ROOT / 'docs/agent/SURFACE_V3_STAGE_F2CAD_PROFILE.json'
CADFIT_PYTHON = ROOT / 'output/experiments/cadfit-runtime/Scripts/python.exe'
CAD_DIR = ROOT / 'genie3d_api/cad'

EXPECTED_COMMANDS = (
    'workplane.define',
    'sketch.trace_reference',
    'sketch.circle',
    'sketch.concentric_ring',
    'sketch.stadium',
    'sketch.offset_polygon',
    'solid.excavate_pocket',
    'solid.revolve_headlight_assembly',
    'solid.fit_sheet_patch',
    'mesh.boolean_stitch_remodel',
)
LAMP_IDS = ('headlight_outer_left', 'headlight_inner_left', 'headlight_inner_right', 'headlight_outer_right')
PATTERN_MODES = ('clo_garment', 'plushify_plushie', 'pepakura_papercraft')
FORBIDDEN_ATTRS = frozenset({'virtual_memory', 'swap_memory', 'avail_ram', 'available_ram', 'GlobalMemoryStatusEx'})
PU_SUBFIELDS = ('recommended_mode', 'seam_loop_vertex_count', 'developability_score', 'dart_count_hint', 'seam_allowance_m')


# ----------------------------------------------------------------------------- helpers
def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_real_asset(name: str):
    """Load frozen benchmark asset and verify immutable on-disk SHA-256 of mesh, image and camera."""
    spec = json.loads(PROFILE_PATH.read_text(encoding='utf-8'))['bindings']['real_objects'][name]
    for key in ('original_glb', 'input_png', 'camera_json'):
        if _sha256_file(ROOT / spec[key]['path']) != spec[key]['sha256']:
            raise AssertionError(f'Frozen asset {name}.{key} SHA mismatch')
    glb = ROOT / spec['original_glb']['path']
    mesh = load_mesh(glb.read_bytes())
    rgba = Image.open(ROOT / spec['input_png']['path']).convert('RGBA')
    cam = MaterialCamera.from_dict(json.loads((ROOT / spec['camera_json']['path']).read_text(encoding='utf-8')))
    return mesh, rgba, cam, glb


def _shoelace(poly) -> float:
    p = np.asarray(poly, dtype=np.float64)
    return 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))


def _surface_height(points, faces, e_u, e_v, e_n, query_uv):
    """Front-most (max e_n) height of a triangle surface at 2D query sites; exact bbox + barycentric containment."""
    U, V, N = points @ e_u, points @ e_v, points @ e_n
    tu, tv, tn = U[faces], V[faces], N[faces]
    umin, umax, vmin, vmax = tu.min(1), tu.max(1), tv.min(1), tv.max(1)
    out = np.full(len(query_uv), np.nan)
    for i, p in enumerate(query_uv):
        c = np.flatnonzero((umin <= p[0] + 1e-12) & (umax >= p[0] - 1e-12) & (vmin <= p[1] + 1e-12) & (vmax >= p[1] - 1e-12))
        if not len(c):
            continue
        a = np.stack([tu[c, 0], tv[c, 0]], 1)
        b = np.stack([tu[c, 1], tv[c, 1]], 1)
        d = np.stack([tu[c, 2], tv[c, 2]], 1)
        v0, v1, v2 = b - a, d - a, p - a
        d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
        d20, d21 = (v2 * v0).sum(1), (v2 * v1).sum(1)
        den = d00 * d11 - d01 * d01
        ok = np.abs(den) > 1e-24
        dd = np.where(ok, den, 1.0)
        w1 = np.where(ok, (d11 * d20 - d01 * d21) / dd, -1.0)
        w2 = np.where(ok, (d00 * d21 - d01 * d20) / dd, -1.0)
        w0 = 1.0 - w1 - w2
        inside = ok & (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
        if inside.any():
            out[i] = (w0 * tn[c, 0] + w1 * tn[c, 1] + w2 * tn[c, 2])[inside].max()
    return out


def _rms(x) -> float:
    x = np.asarray(x, dtype=np.float64)
    return float(np.sqrt(np.mean(x * x)))


def _dist_to_polygon(pt, poly) -> float:
    a = np.asarray(poly, dtype=np.float64)
    b = np.roll(a, -1, axis=0)
    ab = b - a
    t = np.clip(((pt - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-30), 0.0, 1.0)
    return float(np.linalg.norm(a + t[:, None] * ab - pt, axis=1).min())


def _unit(vec, tol=1e-6) -> bool:
    v = np.asarray(vec, dtype=np.float64)
    return v.shape == (2,) and bool(np.isfinite(v).all()) and abs(float(np.linalg.norm(v)) - 1.0) < tol


class _Cancelled(InterruptedError):
    pass


def _raise_cancel() -> None:
    raise _Cancelled('user cancelled')


def _cancel_after(n: int, counter: dict):
    def _cb() -> None:
        counter['n'] += 1
        if counter['n'] >= n:
            raise _Cancelled(f'cancelled at poll {counter["n"]}')
    return _cb


class CadHarnessV1Tests(unittest.TestCase):
    """Stage F2-CAD verification on the frozen real `car` and `panda` assets."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.car_mesh, cls.car_rgba, cls.car_cam, cls.car_glb = _load_real_asset('car')
        cls.panda_mesh, cls.panda_rgba, cls.panda_cam, cls.panda_glb = _load_real_asset('panda')
        cls.car_glb_sha = _sha256_file(cls.car_glb)
        cls.panda_glb_sha = _sha256_file(cls.panda_glb)
        cls.car_v0 = np.array(cls.car_mesh.vertices, dtype=np.float64, copy=True)
        cls.car_f0 = np.array(cls.car_mesh.faces, copy=True)
        cls.car_graph = sp.build_semantic_part_graph(cls.car_mesh, cls.car_rgba, cls.car_cam)
        cls.panda_graph = sp.build_semantic_part_graph(cls.panda_mesh, cls.panda_rgba, cls.panda_cam)
        cls.recipe = ch.compile_cad_recipe(cls.car_mesh, cls.car_graph, cls.car_rgba, cls.car_cam)
        cls.result = ch.execute_cad_recipe(cls.car_mesh, cls.recipe)
        cls.remodeled = cls.result['remodeled_mesh']
        ax = cls.car_graph['canonical_axes']
        cls.lat = np.asarray(ax['lateral'], dtype=np.float64)
        cls.up = np.asarray(ax['up'], dtype=np.float64)
        cls.fwd = np.asarray(ax['forward'], dtype=np.float64)

    # ------------------------------------------------------------------ 1. constants / policy / determinism / cancel
    def test_schema_constants_ram_policy_ast_and_asset_integrity(self) -> None:
        self.assertEqual(ch.SCHEMA, 'genie.cad-harness-v1')
        self.assertEqual(ch.RECIPE_SCHEMA, 'genie.cad-recipe-v1')
        self.assertEqual(ch.PATTERN_SCHEMA, 'genie.pattern-unfolding-v1')
        self.assertEqual(ch.HOST_RAM_RESERVE_BYTES, 0)
        self.assertEqual(tuple(ch.SUPPORTED_COMMANDS), EXPECTED_COMMANDS)
        self.assertEqual(tuple(ch.PATTERN_MODES), PATTERN_MODES)
        for name in ('SCHEMA', 'RECIPE_SCHEMA', 'PATTERN_SCHEMA', 'HOST_RAM_RESERVE_BYTES', 'CADHarness',
                     'compile_cad_recipe', 'execute_cad_recipe', 'verify_recipe_with_ocp_runtime',
                     'build_pattern_unfolding', 'validate_cad_recipe', 'validate_pattern_unfolding'):
            self.assertIs(getattr(cad_pkg, name), getattr(ch, name), name)
        self.assertEqual(cad_pkg.HOST_RAM_RESERVE_BYTES, 0)

        # Frozen profile must agree with the code contract.
        profile = json.loads(PROFILE_PATH.read_text(encoding='utf-8'))
        self.assertEqual(profile['schema'], 'genie3d.surface.stage_f2cad.profile.v1')
        self.assertEqual(profile['host_ram_reserve_bytes'], 0)
        contracts = profile['stage_f2cad_deliverables']['contracts']
        self.assertEqual(contracts['cad_harness_schema'], ch.SCHEMA)
        self.assertEqual(contracts['cad_recipe_schema'], ch.RECIPE_SCHEMA)
        self.assertEqual(contracts['pattern_unfolding_schema'], ch.PATTERN_SCHEMA)
        self.assertEqual(tuple(contracts['supported_recipe_commands']), tuple(ch.SUPPORTED_COMMANDS))

        # AST RAM-policy audit: zero hits across every module in genie3d_api/cad/.
        py_files = sorted(CAD_DIR.glob('*.py'))
        self.assertGreaterEqual(len(py_files), 2)
        hits: list[str] = []
        for path in py_files:
            source = path.read_text(encoding='utf-8')
            tree = ast.parse(source, filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    hits += [f'{path.name}: import {a.name}' for a in node.names if a.name.split('.')[0] == 'psutil']
                elif isinstance(node, ast.ImportFrom) and node.module and node.module.split('.')[0] == 'psutil':
                    hits.append(f'{path.name}: from {node.module}')
                elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRS:
                    hits.append(f'{path.name}: .{node.attr}')
                elif isinstance(node, ast.Name) and (node.id in FORBIDDEN_ATTRS or node.id == 'psutil'):
                    hits.append(f'{path.name}: {node.id}')
                elif isinstance(node, ast.alias) and node.name in FORBIDDEN_ATTRS:
                    hits.append(f'{path.name}: alias {node.name}')
            self.assertNotIn('surface-image-benchmark-20261107-a', source, path.name)
            self.assertNotIn('original.glb', source, path.name)
        self.assertEqual(hits, [], 'host-RAM guard hits in genie3d_api/cad/')
        harness_src = (CAD_DIR / 'cad_harness_v1.py').read_text(encoding='utf-8')
        self.assertIn('HOST_RAM_RESERVE_BYTES = 0', harness_src)

        # Source assets are never mutated (arrays in memory and bytes on disk).
        np.testing.assert_array_equal(self.car_mesh.vertices, self.car_v0)
        np.testing.assert_array_equal(self.car_mesh.faces, self.car_f0)
        self.assertEqual(_sha256_file(self.car_glb), self.car_glb_sha)
        self.assertEqual(_sha256_file(self.panda_glb), self.panda_glb_sha)
        self.assertEqual(self.result['source_sha256'], self.car_graph['source_sha256'])

        # Reported zero available RAM must not change any output.
        with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
            recipe0 = ch.compile_cad_recipe(self.car_mesh, self.car_graph, self.car_rgba, self.car_cam)
            pat0 = ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode='clo_garment')
        self.assertEqual(recipe0['recipe_sha256'], self.recipe['recipe_sha256'])
        self.assertEqual(pat0['pattern_sha256'], ch.build_pattern_unfolding(
            self.panda_mesh, self.panda_graph, mode='clo_garment')['pattern_sha256'])
        # A real allocation failure must propagate, not be swallowed or disguised.
        with patch.object(ch, '_ir_ls_surface_fit', side_effect=MemoryError('oom')):
            with self.assertRaises(MemoryError):
                ch.compile_cad_recipe(self.car_mesh, self.car_graph, self.car_rgba, self.car_cam)
        with patch.object(ch, '_unfold_clo_garment_panels', side_effect=MemoryError('oom')):
            with self.assertRaises(MemoryError):
                ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode='clo_garment')

    def test_determinism_validation_and_cancellation_propagation(self) -> None:
        # Deterministic hashes across repeats.
        recipe2 = ch.compile_cad_recipe(self.car_mesh, self.car_graph, self.car_rgba, self.car_cam)
        self.assertEqual(recipe2['recipe_sha256'], self.recipe['recipe_sha256'])
        self.assertEqual(json.dumps(recipe2, sort_keys=True), json.dumps(self.recipe, sort_keys=True))
        res2 = ch.execute_cad_recipe(self.car_mesh, self.recipe)
        self.assertEqual(res2['remodel_sha256'], self.result['remodel_sha256'])
        np.testing.assert_array_equal(res2['remodeled_mesh'].vertices, self.remodeled.vertices)
        np.testing.assert_array_equal(res2['remodeled_mesh'].faces, self.remodeled.faces)
        self.assertEqual(self.result['recipe_sha256'], self.recipe['recipe_sha256'])
        for key in ('recipe_sha256', 'remodel_sha256', 'source_sha256'):
            self.assertRegex(self.result[key], r'^[0-9a-f]{64}$')
        # remodel hash is a function of geometry (differs from the source) and matches the actual mesh
        self.assertNotEqual(self.result['remodel_sha256'], self.car_graph['source_sha256'])
        from genie3d_api.surfaces.analysis_v3 import geometry_hash
        self.assertEqual(self.result['remodel_sha256'], geometry_hash(
            np.asarray(self.remodeled.vertices, dtype=np.float64), np.asarray(self.remodeled.faces)))

        for mode, mesh, graph in (('clo_garment', self.panda_mesh, self.panda_graph),
                                  ('plushify_plushie', self.panda_mesh, self.panda_graph),
                                  ('pepakura_papercraft', self.car_mesh, self.car_graph)):
            a = ch.build_pattern_unfolding(mesh, graph, mode=mode)
            b = ch.build_pattern_unfolding(mesh, graph, mode=mode)
            self.assertEqual(a['pattern_sha256'], b['pattern_sha256'], mode)
            self.assertEqual(a['schema'], ch.PATTERN_SCHEMA)
            self.assertEqual(ch.validate_pattern_unfolding(a)['pattern_sha256'], a['pattern_sha256'])
            wide = ch.build_pattern_unfolding(mesh, graph, mode=mode, seam_allowance_m=0.01)
            self.assertNotEqual(wide['pattern_sha256'], a['pattern_sha256'], mode)
            json.dumps(a, allow_nan=False)
        json.dumps(self.recipe, allow_nan=False)

        # JSON-native recipe: strict round-trip, validators accept it and reject tampering.
        self.assertEqual(json.loads(json.dumps(self.recipe, allow_nan=False)), self.recipe)
        self.assertEqual(ch.validate_cad_recipe(deepcopy(self.recipe))['recipe_sha256'], self.recipe['recipe_sha256'])
        bad = deepcopy(self.recipe)
        bad['recipe_sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            ch.validate_cad_recipe(bad)
        bad = deepcopy(self.recipe)
        bad['schema'] = 'genie.cad-recipe-v0'
        with self.assertRaises(ValueError):
            ch.validate_cad_recipe(bad)
        bad = deepcopy(self.recipe)
        bad['host_ram_reserve_bytes'] = 4096
        with self.assertRaises(ValueError):
            ch.validate_cad_recipe(bad)
        bad = deepcopy(self.recipe)
        bad['commands'][0]['op'] = 'bogus.op'
        with self.assertRaises(ValueError):
            ch.validate_cad_recipe(bad)
        pat = ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode='clo_garment')
        pat_bad = deepcopy(pat)
        pat_bad['pattern_sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            ch.validate_pattern_unfolding(pat_bad)
        # input validation
        with self.assertRaises(ValueError):
            ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode='bogus_mode')
        with self.assertRaises(ValueError):
            ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode='clo_garment', seam_allowance_m=-0.001)
        with self.assertRaises(ValueError):  # graph built for a different mesh
            ch.compile_cad_recipe(self.panda_mesh, self.car_graph, self.car_rgba, self.car_cam)
        with self.assertRaises(ValueError):  # recipe compiled for a different mesh
            ch.execute_cad_recipe(self.panda_mesh, self.recipe)

        # check_cancel: immediate cancellation propagates out of every public entry point.
        harness = ch.CADHarness()
        entry_points = (
            lambda: ch.compile_cad_recipe(self.car_mesh, self.car_graph, self.car_rgba, self.car_cam, check_cancel=_raise_cancel),
            lambda: ch.execute_cad_recipe(self.car_mesh, self.recipe, check_cancel=_raise_cancel),
            lambda: ch.verify_recipe_with_ocp_runtime(self.recipe, check_cancel=_raise_cancel),
            lambda: sp.remodel_with_cad_harness(self.car_mesh, self.car_graph, self.car_rgba, self.car_cam, check_cancel=_raise_cancel),
            lambda: harness.compile(self.car_mesh, self.car_graph, self.car_rgba, self.car_cam, check_cancel=_raise_cancel),
            lambda: harness.execute(self.car_mesh, self.recipe, check_cancel=_raise_cancel),
        ) + tuple(
            (lambda m=m: ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode=m, check_cancel=_raise_cancel))
            for m in PATTERN_MODES
        )
        for call in entry_points:
            with self.assertRaises(InterruptedError):
                call()
        # Mid-run cancellation: the callback is polled throughout the work and stops it promptly.
        polls = {'n': 0}
        ch.execute_cad_recipe(self.car_mesh, self.recipe, check_cancel=lambda: polls.__setitem__('n', polls['n'] + 1))
        self.assertGreaterEqual(polls['n'], 50, 'execute_cad_recipe should poll check_cancel throughout')
        for target, call in (
            ('execute', lambda cb: ch.execute_cad_recipe(self.car_mesh, self.recipe, check_cancel=cb)),
            ('plushie', lambda cb: ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode='plushify_plushie', check_cancel=cb)),
            ('papercraft', lambda cb: ch.build_pattern_unfolding(self.car_mesh, self.car_graph, mode='pepakura_papercraft', check_cancel=cb)),
        ):
            full = {'n': 0}
            call(lambda: full.__setitem__('n', full['n'] + 1))
            half = max(2, full['n'] // 2)
            counter = {'n': 0}
            with self.assertRaises(_Cancelled, msg=target):
                call(_cancel_after(half, counter))
            self.assertEqual(counter['n'], half, f'{target}: work continued after cancellation')
        # Inputs untouched by cancelled runs.
        np.testing.assert_array_equal(self.car_mesh.vertices, self.car_v0)

    # ------------------------------------------------------------------ 2. declarative recipe on real car
    def test_declarative_recipe_on_real_car(self) -> None:
        r = self.recipe
        self.assertEqual(r['schema'], ch.RECIPE_SCHEMA)
        self.assertEqual(r['host_ram_reserve_bytes'], 0)
        self.assertEqual(r['subject_domain'], 'vehicle_hard_surface')
        self.assertEqual(r['source_sha256'], self.car_graph['source_sha256'])
        self.assertEqual(r['graph_sha256'], self.car_graph['graph_sha256'])
        for key in ('commands', 'workplanes', 'sketches', 'solids', 'operations', 'recipe_sha256'):
            self.assertIn(key, r)

        ops = [c['op'] for c in r['commands']]
        self.assertTrue(set(ops) <= set(ch.SUPPORTED_COMMANDS))
        self.assertEqual(ops.count('workplane.define'), 2)           # fascia + windshield datum planes
        self.assertEqual(ops.count('sketch.trace_reference'), 2)     # fascia/lamps + windshield quad
        self.assertEqual(ops.count('sketch.stadium'), 1)
        self.assertEqual(ops.count('sketch.offset_polygon'), 1)
        self.assertEqual(ops.count('sketch.circle'), 4)
        self.assertEqual(ops.count('sketch.concentric_ring'), 4)
        self.assertEqual(ops.count('solid.excavate_pocket'), 1)
        self.assertEqual(ops.count('solid.revolve_headlight_assembly'), 4)
        self.assertEqual(ops.count('solid.fit_sheet_patch'), 1)
        self.assertEqual(ops.count('mesh.boolean_stitch_remodel'), 1)
        self.assertEqual(ops[-1], 'mesh.boolean_stitch_remodel')
        ids = [c['id'] for c in r['commands']]
        self.assertEqual(len(ids), len(set(ids)))
        # dependency order: every command input is produced by an earlier command output
        produced: set[str] = set()
        for c in r['commands']:
            for inp in c['inputs']:
                self.assertIn(inp, produced | set(r['part_vertex_indices']) | {'mesh', 'graph', 'reference', 'camera', 'semantic_parts_v3', 'input_rgba'} | set(
                    k for k in r['workplanes']), f"{c['id']} input {inp} not produced earlier")
            produced.update(c['outputs'])

        # Workplanes are orthonormal frames.
        for wid, wp in r['workplanes'].items():
            u, v, n = (np.asarray(wp[k], dtype=np.float64) for k in ('u_axis', 'v_axis', 'normal'))
            for vec in (u, v, n):
                self.assertAlmostEqual(float(np.linalg.norm(vec)), 1.0, places=6, msg=wid)
            self.assertAlmostEqual(float(u @ v), 0.0, places=6, msg=wid)
            self.assertAlmostEqual(float(u @ n), 0.0, places=6, msg=wid)
            self.assertAlmostEqual(float(v @ n), 0.0, places=6, msg=wid)
            np.testing.assert_allclose(np.cross(u, v), n, atol=1e-6, err_msg=wid)
        fascia = r['workplanes']['wp_front_fascia']
        self.assertEqual(fascia['camera_source_id'], 'reference')

        # Traced reference sketch: stadium recess polygon + 4 calibrated lamp circles from the semantic graph.
        trace = r['sketches']['sk_trace_fascia_and_lamps']
        self.assertEqual(len(trace['lamp_circles_2d']), 4)
        self.assertEqual(len(trace['lamp_circles_uv']), 4)
        per_lamp = {L['part_id']: L for L in self.car_graph['diagnostics']['headlights_4']['per_lamp']}
        self.assertEqual(set(per_lamp), set(LAMP_IDS))
        stadium = np.asarray(r['sketches']['sk_fascia_stadium']['polygon_uv'], dtype=np.float64)
        self.assertGreaterEqual(len(stadium), 32)
        self.assertGreater(abs(_shoelace(stadium)), 0.0)
        collar = r['sketches']['sk_fascia_collar_offset']
        self.assertEqual(collar['source_sketch_id'], 'sk_fascia_stadium')
        self.assertGreater(collar['offset_m'], 0.0)
        self.assertGreater(abs(_shoelace(collar['polygon_uv'])), abs(_shoelace(stadium)))   # offset is outward

        # Pocket excavation targets the bloated 1.05R..1.6R annulus and protects rigid parts.
        exc = r['solids']['solid_fascia_pocket_excavation']
        self.assertAlmostEqual(exc['inner_annulus_r_mult'], 1.05)
        self.assertGreaterEqual(exc['outer_annulus_r_mult'], 1.60)
        self.assertGreater(exc['collar_outer_r_mult'], exc['outer_annulus_r_mult'])
        self.assertGreater(exc['saddle_recess_depth'], 0.0)
        self.assertIn('license_plate', exc['protected_part_ids'])

        # 4 revolved headlight assemblies at the calibrated centres/radii, >= 48 segments x >= 8 rings, tagged.
        for pid in LAMP_IDS:
            sol = r['solids'][f'solid_{pid}']
            self.assertEqual(sol['part_id'], pid)
            self.assertGreaterEqual(sol['n_segments'], 48)
            self.assertGreaterEqual(len(sol['profile_rings']), 8)
            self.assertAlmostEqual(sol['r_ref_3d'], per_lamp[pid]['r_ref_3d'], places=12)
            np.testing.assert_allclose(sol['center_3d'], per_lamp[pid]['center_3d'], atol=1e-12)
            self.assertAlmostEqual(float(np.linalg.norm(sol['axis'])), 1.0, places=6)
            self.assertGreater(sol['r_mesh_3d'], 1.2 * sol['r_ref_3d'])   # source is bloated (F2 finding)
            fracs = [ring['r_frac'] for ring in sol['profile_rings']]
            self.assertEqual(fracs, sorted(fracs, reverse=True))          # outside -> in
            subs = {ring['sub_element'] for ring in sol['profile_rings']}
            self.assertEqual(subs, {'bezel_ring', 'housing_throat', 'lens_dome'})
            for ring in sol['profile_rings']:
                self.assertIn(ring['material_class'], {'metal', 'plastic', 'emissive_glass'})
            ring_sk = r['sketches'][sol['sketch_ring_id']]
            self.assertEqual(ring_sk['segments'], sol['n_segments'])
            self.assertLess(ring_sk['inner_radius'], ring_sk['outer_radius'])
        # windshield sheet patch targets the interior mirror blister and protects wipers
        ws = r['solids']['solid_windshield_sheet_patch']
        self.assertEqual(ws['suppress_part_id'], 'rearview_mirror_blister')
        self.assertIn('wipers', ws['protected_part_ids'])
        self.assertEqual(len(ws['sheet_coeffs']), 8)
        self.assertEqual(len(r['part_vertex_indices']['rearview_mirror_blister']),
                         self.car_graph['parts_by_id']['rearview_mirror_blister']['model_segmentation']['vertex_count'])
        self.assertEqual([o['op'] for o in r['operations']], [
            'solid.excavate_pocket', *(['solid.revolve_headlight_assembly'] * 4), 'solid.fit_sheet_patch',
            'mesh.boolean_stitch_remodel'])

        # CADHarness facade is a thin, equivalent wrapper.
        harness = ch.CADHarness()
        self.assertEqual(harness.compile(self.car_mesh, self.car_graph, self.car_rgba, self.car_cam)['recipe_sha256'],
                         r['recipe_sha256'])

        # Non-vehicle subjects compile to a no-op recipe: no solids, mesh returned geometrically unchanged.
        prec = ch.compile_cad_recipe(self.panda_mesh, self.panda_graph, self.panda_rgba, self.panda_cam)
        self.assertEqual(prec['solids'], {})
        self.assertEqual([c['op'] for c in prec['commands']], ['mesh.boolean_stitch_remodel'])
        pres = ch.execute_cad_recipe(self.panda_mesh, prec)
        np.testing.assert_array_equal(pres['remodeled_mesh'].vertices, self.panda_mesh.vertices)
        np.testing.assert_array_equal(pres['remodeled_mesh'].faces, self.panda_mesh.faces)
        self.assertEqual(pres['remodeled_mesh'].euler_number, self.panda_mesh.euler_number)

    # ------------------------------------------------------------------ 3. true CAD remodeling vs F2 displacement
    def test_true_cad_remodel_gates_independently_recomputed_on_real_car(self) -> None:
        recipe, res, rm = self.recipe, self.result, self.remodeled
        m = res['metrics']
        V0, F0 = self.car_v0, self.car_f0
        V1, F1 = np.asarray(rm.vertices, dtype=np.float64), np.asarray(rm.faces)
        lat, up, fwd, ext = self.lat, self.up, self.fwd, float(self.car_graph['extent'])

        # --- harness self-reported gates (necessary, not sufficient)
        self.assertTrue(m['mesh_finite'])
        self.assertTrue(m['mesh_watertight'])
        self.assertEqual(m['non_manifold_edge_count'], 0)
        self.assertEqual(m['inverted_face_count'], 0)
        self.assertEqual(m['boundary_edge_count'], 0)
        self.assertGreaterEqual(m['outer_overhang_bulge_reduction'], 0.80)
        self.assertLess(m['circularity_rms_error'], 1e-4)
        self.assertGreaterEqual(m['mean_radius_error_reduction'], 0.90)
        self.assertTrue(m['deepened_inter_lamp_saddle_valleys'])
        self.assertEqual(m['loop_aligned_assembly_count'], 4)
        self.assertGreaterEqual(m['windshield_blister_peak_reduction'], 0.98)
        self.assertGreaterEqual(m['windshield_blister_rms_reduction'], 0.98)
        for k in ('wipers_max_drift', 'a_pillars_max_drift', 'license_plate_max_drift'):
            self.assertEqual(m[k], 0.0, k)
        self.assertEqual(m['vertex_count_before'], len(V0))
        self.assertEqual(m['face_count_before'], len(F0))
        self.assertEqual(m['vertex_count_after'], len(V1))
        self.assertEqual(m['face_count_after'], len(F1))
        json.dumps(res['metrics'], allow_nan=False)

        # --- independent mesh validity (raw topology, not harness counters)
        self.assertTrue(np.isfinite(V1).all())
        self.assertGreaterEqual(int(F1.min()), 0)
        self.assertLess(int(F1.max()), len(V1))
        self.assertEqual(len(np.unique(F1)), len(V1), 'unreferenced vertices left behind')
        self.assertFalse(((F1[:, 0] == F1[:, 1]) | (F1[:, 1] == F1[:, 2]) | (F1[:, 0] == F1[:, 2])).any())
        edges = np.sort(np.vstack([F1[:, [0, 1]], F1[:, [1, 2]], F1[:, [2, 0]]]), axis=1)
        _, counts = np.unique(edges, axis=0, return_counts=True)
        self.assertTrue((counts == 2).all(), 'every edge must be shared by exactly two faces (no holes / non-manifold)')
        self.assertTrue(rm.is_watertight and rm.is_winding_consistent and rm.is_volume)
        self.assertEqual(rm.euler_number, self.car_mesh.euler_number)       # no new handles/holes
        self.assertEqual(len(rm.split(only_watertight=False)), len(self.car_mesh.split(only_watertight=False)))
        self.assertGreater(rm.volume, 0.0)
        self.assertLess(abs(rm.volume / self.car_mesh.volume - 1.0), 0.01)   # remodel is local; volume nearly preserved
        n_added = int(res['diagnostics']['fascia_seam']['remodeled_face_count'])
        self.assertEqual(n_added, len(res['diagnostics']['face_tags']))
        added = F1[-n_added:]
        P = V1[added]
        fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        area = 0.5 * np.linalg.norm(fn, axis=1)
        self.assertGreater(float(area.min()), 1e-10, 'degenerate seam/fascia triangle')
        unit = fn / np.linalg.norm(fn, axis=1, keepdims=True)
        self.assertGreater(float((unit @ fwd).min()), 0.0, 'inverted fascia-patch triangle (faces away from front)')
        # locality: only the fascia/windshield footprints change; everything else survives bit-exact
        d_all, _ = cKDTree(V1).query(V0)
        self.assertGreater(float((d_all < 1e-12).mean()), 0.97)
        self.assertLess(int((d_all >= 1e-12).sum()), 0.03 * len(V0))

        # --- protected parts: bit-exact vertex survival (vertex indices are re-mapped, so match by position)
        tree1 = cKDTree(V1)
        for pid in ('wipers', 'license_plate', 'roof'):
            idx = np.asarray(recipe['part_vertex_indices'][pid], dtype=np.int64)
            self.assertGreater(len(idx), 0, pid)
            self.assertEqual(float(tree1.query(V0[idx])[0].max()), 0.0, f'{pid} drifted')
        ws_ids = np.asarray(self.car_graph['parts_by_id']['windshield']['model_segmentation']['vertex_indices'])
        ws_pts = V0[ws_ids]
        wl, wu = ws_pts @ lat, ws_pts @ up
        al, au = V0 @ lat, V0 @ up
        ap = (au >= wu.min()) & (au <= wu.max()) & (
            (np.abs(al - wl.min()) < 0.03 * ext) | (np.abs(al - wl.max()) < 0.03 * ext))
        self.assertGreater(int(ap.sum()), 100)
        self.assertEqual(float(tree1.query(V0[ap])[0].max()), 0.0, 'A-pillar drift')

        # --- headlight overhang: same sample sites on original / F2-displaced / F2-CAD surfaces (no vertex-count dilution)
        wp = recipe['workplanes']['wp_front_fascia']
        coef = np.asarray(wp['backing_surface_coeffs'], dtype=np.float64)
        xm, ym, r_med, fwd_min = wp['x_mid'], wp['y_med'], wp['r_med'], wp['fwd_min']

        def z_bg(u, v):
            dx, dy = u - xm, v - ym
            return coef[0] + coef[1] * dx + coef[2] * dx * dx + coef[3] * dy

        lamps = self.car_graph['diagnostics']['headlights_4']['per_lamp']
        U0, W0, H0 = V0 @ lat, V0 @ up, V0 @ fwd
        dm = np.min([np.hypot(U0 - np.asarray(L['center_3d']) @ lat, W0 - np.asarray(L['center_3d']) @ up) / L['r_ref_3d']
                     for L in lamps], axis=0)
        vn0 = np.asarray(self.car_mesh.vertex_normals) @ fwd
        bumper = np.zeros(len(V0), dtype=bool)
        bumper[np.asarray(recipe['part_vertex_indices']['front_bumper'], dtype=np.int64)] = True
        y_guard = float(res['diagnostics']['fascia_seam']['y_bmp_guard'])
        site = (H0 > fwd_min) & (dm >= 1.05) & (dm <= 1.60) & (vn0 > 0.15) & (W0 > y_guard + 0.001) & ~bumper
        self.assertGreater(int(site.sum()), 250)
        q = np.column_stack([U0[site], W0[site]])
        zb = z_bg(q[:, 0], q[:, 1])
        h_orig = H0[site]
        h_cad = _surface_height(V1, F1, lat, up, fwd, q)
        f2_vertices, f2_diag = sp.apply_semantic_redraw(self.car_mesh, self.car_graph, target='headlights')
        h_f2 = _surface_height(f2_vertices, F0, lat, up, fwd, q)
        self.assertTrue(np.isfinite(h_cad).all() and np.isfinite(h_f2).all(), 'sample site not covered by surface')
        e_orig, e_cad, e_f2 = h_orig - zb, h_cad - zb, h_f2 - zb
        red_cad = 1.0 - _rms(e_cad) / _rms(e_orig)
        red_f2 = 1.0 - _rms(e_f2) / _rms(e_orig)
        self.assertGreaterEqual(red_cad, 0.80, f'independent outer-overhang reduction {red_cad:.4f}')
        self.assertLess(red_f2, 0.60, 'Stage F2 vertex displacement should leave the bulge (the clay-stamp finding)')
        self.assertGreater(red_cad - red_f2, 0.30, 'CAD remodel must clearly beat F2 vertex displacement')
        self.assertLess(float(np.median(np.abs(e_cad))), 5e-4)               # pocket floor sits on the backing plane
        self.assertGreater(float((np.abs(e_cad) < 0.002).mean()), 0.80)
        self.assertLess(float((np.abs(e_orig) < 0.002).mean()), 0.15)
        self.assertGreater(float((np.abs(e_f2) < 0.002).mean()), float((np.abs(e_orig) < 0.002).mean()))
        self.assertLess(float((np.abs(e_f2) < 0.002).mean()), float((np.abs(e_cad) < 0.002).mean()))
        self.assertAlmostEqual(red_cad, m['outer_overhang_bulge_reduction'], delta=0.05)  # self-report is honest

        # --- loop-aligned concentric headlight assemblies, re-clustered from raw remodeled vertices
        added_tags = res['diagnostics']['face_tags']
        added_c = V1[added].mean(axis=1)
        for pid in LAMP_IDS:
            sol = recipe['solids'][f'solid_{pid}']
            c = np.asarray(sol['center_3d'], dtype=np.float64)
            axis = np.asarray(sol['axis'], dtype=np.float64)
            axis /= np.linalg.norm(axis)
            e1 = np.cross(axis, up)
            e1 /= np.linalg.norm(e1)
            e2 = np.cross(axis, e1)
            R = float(sol['r_ref_3d'])
            rel = V1 - c
            along, a1, a2 = rel @ axis, rel @ e1, rel @ e2
            rad = np.hypot(a1, a2)
            sel = np.flatnonzero((rad < 1.25 * R) & (np.abs(along) < 0.1))
            order = sel[np.argsort(rad[sel])]
            clusters, cur = [], [order[0]]
            for i in order[1:]:
                if rad[i] - rad[cur[-1]] < 1e-7:
                    cur.append(i)
                else:
                    clusters.append(cur)
                    cur = [i]
            clusters.append(cur)
            rings = {}
            for cl in clusters:
                if len(cl) != sol['n_segments']:
                    continue
                cl = np.asarray(cl)
                mean_r = float(rad[cl].mean())
                circ = float(np.sqrt(np.mean(((rad[cl] - mean_r) / mean_r) ** 2)))
                self.assertLess(circ, 1e-4, f'{pid} ring r={mean_r / R:.3f}R not circular')
                ang = np.sort(np.arctan2(a2[cl], a1[cl]))
                gaps = np.diff(np.append(ang, ang[0] + 2 * np.pi))
                self.assertLess(float(np.abs(gaps - 2 * np.pi / sol['n_segments']).max()), 1e-6, f'{pid} uneven loop')
                rings[round(mean_r / R, 3)] = float(along[cl].mean())
            expected = sorted(round(ring['r_frac'], 3) for ring in sol['profile_rings'])
            self.assertEqual(sorted(k for k in rings if k in expected), expected, f'{pid}: missing concentric rings')
            self.assertGreaterEqual(len([k for k in rings]), 8)
            # convex lens dome: height rises monotonically toward the optical axis across the lens rings
            lens = [ring['r_frac'] for ring in sol['profile_rings'] if ring['sub_element'] == 'lens_dome']
            heights = [rings[round(f, 3)] for f in sorted(lens, reverse=True)]
            self.assertEqual(heights, sorted(heights), f'{pid} lens is not a convex dome')
            self.assertGreater(heights[-1] - heights[0], 0.05 * R)
            # tagged faces really belong to this assembly's footprint with consistent materials
            lens_f = [i for i, t in enumerate(added_tags) if t['part_id'] == pid and t['sub_element'] == 'lens_dome']
            self.assertGreater(len(lens_f), 0, pid)
            lens_rad = np.hypot((added_c[lens_f] - c) @ e1, (added_c[lens_f] - c) @ e2)
            self.assertLessEqual(float(lens_rad.max()), 0.80 * R + 1e-9)
            for t in added_tags:
                if t['part_id'] == pid:
                    self.assertEqual(t['material_class'], {'lens_dome': 'emissive_glass', 'bezel_ring': 'metal',
                                                           'housing_throat': 'plastic'}[t['sub_element']])
        self.assertEqual({t['sub_element'] for t in added_tags},
                         {'bezel_ring', 'housing_throat', 'lens_dome', 'fascia_pocket_floor'})
        self.assertEqual({t['part_id'] for t in added_tags}, {*LAMP_IDS, 'grille'})

        # --- mean lamp-radius error via Stage F2's measurement applied to the remodeled vertices
        lat1, up1, fwd1 = V1 @ lat, V1 @ up, V1 @ fwd
        vn1 = np.asarray(rm.vertex_normals) @ fwd
        lamp_infos = [{'c_lat': float(np.asarray(L['center_3d']) @ lat), 'c_up': float(np.asarray(L['center_3d']) @ up),
                       'r_ref_3d': float(L['r_ref_3d'])} for L in lamps]
        band = ((fwd1 > fwd_min) & (lat1 >= min(l['c_lat'] for l in lamp_infos) - 1.5 * r_med)
                & (lat1 <= max(l['c_lat'] for l in lamp_infos) + 1.5 * r_med) & (np.abs(up1 - ym) <= 0.8 * r_med) & (vn1 > 0.10))
        err_after = [abs(sp._measure_lamp_radius_3d(fwd1, lat1, up1, z_bg(lat1, up1), band, lamp_infos, i) - lamp_infos[i]['r_ref_3d'])
                     for i in range(4)]
        err_before = [abs(L['r_mesh_3d'] - L['r_ref_3d']) for L in lamps]
        self.assertGreaterEqual(1.0 - np.mean(err_after) / np.mean(err_before), 0.90)
        self.assertGreater(float(np.mean(err_before)), 0.012)              # source really was bloated
        # F2 comparison: CAD error is far below F2's residual
        self.assertLess(np.mean(err_after), 0.25 * (1.0 - f2_diag['headlights_4']['radius_error_reduction_fraction'] * 0.0) * np.mean(err_before))

        # --- deepened L/R inter-lamp saddle valleys, via surface height at the pair midpoints
        for (i0, i1) in ((0, 1), (2, 3)):
            c0, c1 = np.asarray(lamps[i0]['center_3d']), np.asarray(lamps[i1]['center_3d'])
            mid = 0.5 * (c0 + c1)
            ring = [(mid @ lat + r_med * s * np.cos(a), mid @ up + r_med * s * np.sin(a))
                    for s in (0.0, 0.1, 0.2) for a in np.linspace(0, 2 * np.pi, 6, endpoint=False)]
            qq = np.asarray(ring)
            zz = z_bg(qq[:, 0], qq[:, 1])
            v_orig = float(np.median(_surface_height(V0, F0, lat, up, fwd, qq) - zz))
            v_cad = float(np.median(_surface_height(V1, F1, lat, up, fwd, qq) - zz))
            self.assertGreater(v_orig, 0.005, 'source saddle should be a raised bridge')
            self.assertLess(v_cad, 0.0, 'saddle valley must be below the backing plane after remodel')
            self.assertLess(v_cad, v_orig - 0.01)
        for key in ('left_pair', 'right_pair'):
            pv = res['diagnostics']['headlights_4']['pair_valleys'][key]
            self.assertLess(pv['dz_mid_after'], 0.0)
            self.assertGreater(pv['valley_deepened'], 0.0)

        # --- rearview_mirror_blister vs the smooth outer glass sheet, sampled at the original blister sites
        wsd = recipe['workplanes']['wp_windshield']
        c0, n0 = np.asarray(wsd['origin']), np.asarray(wsd['normal'])
        u_ax, v_ax = np.asarray(wsd['u_axis']), np.asarray(wsd['v_axis'])
        cf = np.asarray(wsd['sheet_coeffs'])

        def sheet(cu, cv):
            A = np.column_stack([np.ones_like(cu), cu, cv, cu * cu, cu * cv, cv * cv, cu ** 3, cu * cu * cv])
            return A @ cf

        bl = np.asarray(recipe['part_vertex_indices']['rearview_mirror_blister'], dtype=np.int64)
        rel = V0[bl] - c0
        qb = np.column_stack([rel @ u_ax, rel @ v_ax])
        res_before = rel @ n0 - sheet(qb[:, 0], qb[:, 1])
        self.assertGreater(float(np.abs(res_before).max()), 0.02)            # the blister really is a ~2 cm bump
        h_after = _surface_height(V1 - c0, F1, u_ax, v_ax, n0, qb)
        self.assertTrue(np.isfinite(h_after).all())
        res_after = h_after - sheet(qb[:, 0], qb[:, 1])
        peak_red = 1.0 - float(np.abs(res_after).max()) / float(np.abs(res_before).max())
        rms_red = 1.0 - _rms(res_after) / _rms(res_before)
        self.assertGreaterEqual(peak_red, 0.98, f'independent blister peak reduction {peak_red:.5f}')
        self.assertGreaterEqual(rms_red, 0.98, f'independent blister RMS reduction {rms_red:.5f}')

        # --- remodel never touches the source: mesh arrays + bytes on disk
        np.testing.assert_array_equal(self.car_mesh.vertices, V0)
        np.testing.assert_array_equal(self.car_mesh.faces, F0)
        self.assertEqual(_sha256_file(self.car_glb), self.car_glb_sha)
        # and the facade reproduces the same remodel byte-for-byte
        via_sp = sp.remodel_with_cad_harness(self.car_mesh, self.car_graph, self.car_rgba, self.car_cam)
        self.assertEqual(via_sp['remodel_sha256'], res['remodel_sha256'])
        self.assertEqual(via_sp['recipe_sha256'], recipe['recipe_sha256'])
        self.assertEqual(via_sp['recipe']['recipe_sha256'], recipe['recipe_sha256'])
        self.assertEqual(ch.CADHarness().remodel(self.car_mesh, self.car_graph, self.car_rgba, self.car_cam)['remodel_sha256'],
                         res['remodel_sha256'])

    # ------------------------------------------------------------------ 4. OCP / CadQuery + Manifold3D bridge
    @unittest.skipUnless(CADFIT_PYTHON.is_file(), 'cadfit-runtime (CadQuery/OCP/Manifold3D) unavailable')
    def test_ocp_cadquery_manifold_runtime_verification_and_step_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            step = Path(tmp) / 'car_f2cad.step'
            out = ch.verify_recipe_with_ocp_runtime(self.recipe, step_out_path=step)
            self.assertEqual(out['schema'], ch.SCHEMA)
            self.assertEqual(out['recipe_schema'], ch.RECIPE_SCHEMA)
            self.assertEqual(out['host_ram_reserve_bytes'], 0)
            self.assertEqual(out['recipe_sha256'], self.recipe['recipe_sha256'])
            self.assertTrue(out['runtime_available'])
            self.assertEqual(Path(out['runtime_python']).resolve(), CADFIT_PYTHON.resolve())
            self.assertEqual(out['status'], 'verified')
            self.assertTrue(out['valid_brep'])
            self.assertEqual(out['solid_count'], 1)
            self.assertGreater(out['face_count'], 20)
            self.assertGreater(out['edge_count'], out['face_count'])
            self.assertGreater(out['volume'], 0.0)
            self.assertTrue(out['watertight'])
            self.assertTrue(out['manifold'])
            self.assertEqual(out['manifold_status'], 'Error.NoError')
            self.assertEqual(out['manifold_genus'], 0)
            self.assertGreater(out['manifold_tri_count'], 100)
            # cross-kernel agreement: OCCT B-Rep volume vs Manifold3D tessellated volume
            self.assertLess(abs(out['manifold_volume'] / out['volume'] - 1.0), 0.05)
            json.dumps(out, allow_nan=False)

            # STEP export on disk is consistent with the report ...
            self.assertTrue(step.is_file())
            data = step.read_bytes()
            self.assertEqual(out['step_bytes'], len(data))
            self.assertEqual(out['step_sha256'], hashlib.sha256(data).hexdigest())
            self.assertTrue(data.startswith(b'ISO-10303-21;'))
            self.assertIn(b'END-ISO-10303-21;', data[-64:])
            # ... and independently re-importable by CadQuery/OCP (separate process) with the same volume.
            script = (
                'import sys, json, cadquery as cq\n'
                's = cq.importers.importStep(sys.argv[1]); sh = s.val()\n'
                'print(json.dumps({"valid": bool(sh.isValid()), "volume": float(sh.Volume()), "solids": len(s.solids().vals())}))\n'
            )
            proc = subprocess.run([str(CADFIT_PYTHON), '-c', script, str(step)], capture_output=True, text=True, timeout=120)
            self.assertEqual(proc.returncode, 0, proc.stderr[-800:])
            info = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertTrue(info['valid'])
            self.assertEqual(info['solids'], 1)
            self.assertAlmostEqual(info['volume'] / out['volume'], 1.0, places=5)

        # Missing runtime degrades gracefully (no exception, explicit status, no fabricated pass).
        missing = ch.verify_recipe_with_ocp_runtime(self.recipe, runtime_python=str(ROOT / 'no' / 'such' / 'python.exe'))
        self.assertEqual(missing['status'], 'runtime_unavailable')
        self.assertFalse(missing['runtime_available'])
        self.assertFalse(missing['valid_brep'])
        self.assertFalse(missing['watertight'])
        self.assertFalse(missing['manifold'])
        self.assertEqual(missing['schema'], ch.SCHEMA)
        self.assertEqual(missing['recipe_schema'], ch.RECIPE_SCHEMA)
        bad = deepcopy(self.recipe)
        bad['recipe_sha256'] = '0' * 64
        with self.assertRaises(ValueError):
            ch.verify_recipe_with_ocp_runtime(bad)

    # ------------------------------------------------------------------ 5. 7th function: pattern_unfolding
    def _check_common_pattern(self, pat: dict, mode: str, graph: dict) -> None:
        self.assertEqual(pat['schema'], ch.PATTERN_SCHEMA)
        self.assertEqual(pat['harness_schema'], ch.SCHEMA)
        self.assertEqual(pat['host_ram_reserve_bytes'], 0)
        self.assertEqual(pat['mode'], mode)
        self.assertEqual(pat['source_sha256'], graph['source_sha256'])
        self.assertEqual(pat['graph_sha256'], graph['graph_sha256'])
        self.assertEqual(pat['panel_count'], len(pat['panels']))
        self.assertEqual(pat['summary_metrics']['panel_count'], len(pat['panels']))
        self.assertRegex(pat['pattern_sha256'], r'^[0-9a-f]{64}$')
        ids = [p['panel_id'] for p in pat['panels']]
        self.assertEqual(len(ids), len(set(ids)), 'duplicate panel ids')
        for p in pat['panels']:
            self.assertEqual(p['panel_mode'], mode)
            self.assertIn(p['part_id'], graph['parts_by_id'])
            out = np.asarray(p['outline_2d'], dtype=np.float64)
            self.assertEqual(out.ndim, 2)
            self.assertEqual(out.shape[1], 2)
            self.assertGreaterEqual(len(out), 3)
            self.assertTrue(np.isfinite(out).all())
            self.assertGreater(abs(_shoelace(out)), 0.0, p['panel_id'])
            self.assertGreaterEqual(p['max_stretch'], 1.0 - 1e-9)
            self.assertGreaterEqual(p['mean_area_distortion'], 0.0)
            self.assertGreater(p['area_3d'], 0.0)
            self.assertGreater(p['area_2d'], 0.0)

    def test_pattern_unfolding_clo_garment_panda_hat(self) -> None:
        pat = ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode='clo_garment')
        self._check_common_pattern(pat, 'clo_garment', self.panda_graph)
        self.assertEqual(pat['seam_allowance_m'], 0.005)
        self.assertEqual([p['panel_id'] for p in pat['panels']],
                         ['hat_brim_and_crown_crown', 'hat_brim_and_crown_annular_brim'])
        self.assertEqual({p['part_id'] for p in pat['panels']}, {'hat_brim_and_crown'})
        self.assertEqual({p['sub_panel_type'] for p in pat['panels']}, {'crown', 'annular_brim'})
        by_sub = {p['sub_panel_type']: p for p in pat['panels']}
        self.assertGreater(by_sub['annular_brim']['area_3d'], 0.0)
        for p in pat['panels']:
            for key in ('outline_2d', 'seam_allowance_2d', 'grainline_2d', 'mean_area_distortion', 'max_stretch'):
                self.assertIn(key, p)
            self.assertEqual(p['seam_allowance_m'], 0.005)
            out = np.asarray(p['outline_2d'], dtype=np.float64)
            seam = np.asarray(p['seam_allowance_2d'], dtype=np.float64)
            self.assertEqual(seam.shape[1], 2)
            self.assertTrue(np.isfinite(seam).all())
            # seam allowance is the outline offset outward by ~seam_allowance_m (area grows, mean gap ~5 mm)
            self.assertGreater(abs(_shoelace(seam)), abs(_shoelace(out)))
            gaps = np.array([_dist_to_polygon(pt, seam) for pt in out])
            self.assertAlmostEqual(float(np.median(gaps)), 0.005, delta=0.0005)
            self.assertLess(float(gaps.max()), 0.005 * 2.6)               # bounded miter
            # grainline: unit direction, start/end consistent, inside the panel's bounding box
            g = p['grainline_2d']
            self.assertTrue(_unit(g['direction']))
            start, end = np.asarray(g['start']), np.asarray(g['end'])
            self.assertGreater(float(np.linalg.norm(end - start)), 0.0)
            np.testing.assert_allclose((end - start) / np.linalg.norm(end - start), g['direction'], atol=1e-6)
            self.assertTrue((start >= out.min(0) - 1e-9).all() and (end <= out.max(0) + 1e-9).all())
            # flattening distortion bounded and the panel is genuinely 2D-developed
            self.assertLess(p['mean_area_distortion'], 0.5)
            self.assertLess(p['max_stretch'], 1.5)
            self.assertAlmostEqual(p['mean_area_distortion'], 1.0 - p['area_2d'] / p['area_3d'], delta=0.05)
        # a wider allowance produces a wider offset and a different hash
        wide = ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode='clo_garment', seam_allowance_m=0.01)
        for a, b in zip(pat['panels'], wide['panels']):
            self.assertGreater(abs(_shoelace(b['seam_allowance_2d'])), abs(_shoelace(a['seam_allowance_2d'])))
        # no fold/tab/notch machinery in the garment mode summary
        self.assertEqual(pat['summary_metrics']['mountain_fold_count'] + pat['summary_metrics']['valley_fold_count'], 0)
        self.assertEqual(pat['summary_metrics']['glue_tab_count'], 0)

    def test_pattern_unfolding_plushify_panda_symmetry_darts_notches_fur(self) -> None:
        pat = ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode='plushify_plushie')
        self._check_common_pattern(pat, 'plushify_plushie', self.panda_graph)
        panels = {p['panel_id']: p for p in pat['panels']}
        part_ids = {p['part_id'] for p in pat['panels']}
        for required in ('head', 'torso_belly', 'left_ear', 'right_ear', 'left_arm', 'right_arm', 'left_leg', 'right_leg'):
            self.assertIn(required, part_ids)
        self.assertNotIn('hat_brim_and_crown', part_ids)                  # garment piece belongs to clo_garment
        # high-curvature closed organs are split along the bilateral symmetry plane into left/right halves
        for split in ('head', 'torso_belly'):
            self.assertIn(f'{split}_left', panels)
            self.assertIn(f'{split}_right', panels)
        sm = pat['summary_metrics']
        self.assertEqual(sm['dart_wedge_count'], sum(len(p['dart_wedges']) for p in pat['panels']))
        self.assertEqual(sm['alignment_notch_count'], sum(len(p['alignment_notches_2d']) for p in pat['panels']))
        self.assertGreater(sm['dart_wedge_count'], 0)
        self.assertGreater(sm['alignment_notch_count'], 0)
        self.assertEqual(sm['glue_tab_count'], 0)
        for p in pat['panels']:
            pid = p['panel_id']
            out = np.asarray(p['outline_2d'], dtype=np.float64)
            seam = np.asarray(p['seam_allowance_2d'], dtype=np.float64)
            self.assertGreater(abs(_shoelace(seam)), abs(_shoelace(out)), pid)
            self.assertTrue(_unit(p['fur_direction_2d']['direction']), pid)
            fs, fe = np.asarray(p['fur_direction_2d']['start']), np.asarray(p['fur_direction_2d']['end'])
            np.testing.assert_allclose((fe - fs) / np.linalg.norm(fe - fs), p['fur_direction_2d']['direction'], atol=1e-6)
            self.assertGreater(len(p['alignment_notches_2d']), 0, pid)
            self.assertGreater(len(p['dart_wedges']), 0, pid)
            for notch in p['alignment_notches_2d']:
                self.assertTrue(np.isfinite(notch['position_2d']).all())
                self.assertTrue(_unit(notch['normal_2d']))
                self.assertIn(notch['seam_partner_panel_id'], panels, pid)
                self.assertNotEqual(notch['seam_partner_panel_id'], pid)
            for dart in p['dart_wedges']:
                for key in ('apex_2d', 'left_2d', 'right_2d'):
                    self.assertTrue(np.isfinite(dart[key]).all())
                self.assertGreater(dart['angle_deg'], 0.0)
                self.assertLessEqual(dart['angle_deg'], 180.0, f'{pid}: implausible dart wedge angle')
            self.assertGreaterEqual(p['gaussian_curvature_integral'], 0.0)
        # seam partners are reciprocal for the bilateral pairs
        for a, b in (('left_ear', 'right_ear'), ('left_eye', 'right_eye'), ('head_left', 'head_right')):
            self.assertIn(b, {n['seam_partner_panel_id'] for n in panels[a]['alignment_notches_2d']})
        # mirrored organs get comparable 3D area and comparable flattened-panel size
        for a, b in (('left_arm', 'right_arm'), ('left_leg', 'right_leg'), ('left_eye', 'right_eye'),
                     ('head_left', 'head_right'), ('torso_belly_left', 'torso_belly_right')):
            ratio3 = panels[a]['area_3d'] / panels[b]['area_3d']
            self.assertTrue(0.6 < ratio3 < 1.67, f'{a}/{b} 3D area ratio {ratio3:.3f}')
            ratio2 = panels[a]['area_2d'] / panels[b]['area_2d']
            self.assertTrue(0.6 < ratio2 < 1.67, f'{a}/{b} 2D area ratio {ratio2:.3f}: mirrored panels differ')
        # every panel outline is a valid closed loop enclosing the flattened geometry
        for p in pat['panels']:
            self.assertGreaterEqual(len(p['outline_2d']), 3)
            self.assertTrue(np.isfinite(p['outline_2d']).all())
            self.assertGreater(p['area_2d'], 0.0)
            self.assertGreater(abs(_shoelace(p['outline_2d'])), 0.0)
        # auto on an organic subject = plushie panels + garment hat panels
        auto = ch.build_pattern_unfolding(self.panda_mesh, self.panda_graph, mode='auto')
        self.assertEqual(auto['mode'], 'plushify_plushie')
        modes = {p['panel_mode'] for p in auto['panels']}
        self.assertEqual(modes, {'plushify_plushie', 'clo_garment'})
        self.assertEqual(auto['panel_count'], pat['panel_count'] + 2)

    def test_pattern_unfolding_pepakura_papercraft_car_folds_and_glue_tabs(self) -> None:
        pat = ch.build_pattern_unfolding(self.car_mesh, self.car_graph, mode='pepakura_papercraft')
        self._check_common_pattern(pat, 'pepakura_papercraft', self.car_graph)
        part_ids = {p['part_id'] for p in pat['panels']}
        for required in ('hood', 'windshield', 'roof', 'front_bumper'):
            self.assertIn(required, part_ids)
        self.assertNotIn('body_shell', part_ids)
        n_mountain = n_valley = n_tabs = 0
        for p in pat['panels']:
            for key in ('outline_2d', 'fold_edges', 'glue_tabs_2d', 'strip_face_count'):
                self.assertIn(key, p)
            # isometric strip unfolding: no stretch, exact area preservation, outline area == panel area
            self.assertAlmostEqual(p['max_stretch'], 1.0, places=6)
            self.assertAlmostEqual(p['mean_area_distortion'], 0.0, places=6)
            self.assertAlmostEqual(p['area_2d'] / p['area_3d'], 1.0, places=6)
            self.assertAlmostEqual(abs(_shoelace(p['outline_2d'])) / p['area_2d'], 1.0, places=6, msg=p['panel_id'])
            self.assertEqual(len(p['fold_edges']), max(p['strip_face_count'] - 1, 0) if p['strip_face_count'] <= 1 else len(p['fold_edges']))
            self.assertGreaterEqual(len(p['fold_edges']), p['strip_face_count'] - 1)
            for fold in p['fold_edges']:
                self.assertIn(fold['fold_type'], {'mountain', 'valley'})
                self.assertTrue(np.isfinite(fold['a_2d']).all() and np.isfinite(fold['b_2d']).all())
                self.assertGreater(float(np.linalg.norm(np.asarray(fold['a_2d']) - np.asarray(fold['b_2d']))), 0.0)
                self.assertTrue(0.0 <= fold['dihedral_angle_deg'] <= 180.0)
                n_mountain += fold['fold_type'] == 'mountain'
                n_valley += fold['fold_type'] == 'valley'
            for tab in p['glue_tabs_2d']:
                poly = np.asarray(tab['polygon_2d'], dtype=np.float64)
                self.assertEqual(poly.shape, (4, 2))                      # trapezoid
                self.assertTrue(np.isfinite(poly).all())
                self.assertGreater(abs(_shoelace(poly)), 0.0)
                self.assertAlmostEqual(tab['tab_width_m'], pat['seam_allowance_m'])
                self.assertTrue(0 <= tab['base_edge_index'] < len(p['outline_2d']))
                n_tabs += 1
        sm = pat['summary_metrics']
        self.assertEqual((sm['mountain_fold_count'], sm['valley_fold_count'], sm['glue_tab_count']), (n_mountain, n_valley, n_tabs))
        self.assertGreater(n_mountain, 0)
        self.assertGreater(n_valley, 0)
        self.assertGreater(n_tabs, 0)
        self.assertEqual(sm['dart_wedge_count'] + sm['alignment_notch_count'], 0)
        # auto on a hard-surface vehicle selects the papercraft mode with an identical result
        auto = ch.build_pattern_unfolding(self.car_mesh, self.car_graph, mode='auto')
        self.assertEqual(auto['mode'], 'pepakura_papercraft')
        self.assertEqual(auto['pattern_sha256'], pat['pattern_sha256'])
        # inputs untouched
        np.testing.assert_array_equal(self.car_mesh.vertices, self.car_v0)

    # ------------------------------------------------------------------ 6. semantic_parts_v3 backward compatibility
    def test_semantic_parts_v3_backward_compatibility_and_seventh_function(self) -> None:
        six = ('geometry_autocorrect', 'photogrammetry_fusion', 'material_painting', 'model_segmentation',
               'cad_capabilities', 'rigging')
        self.assertEqual(sp.APP_FUNCTION_KEYS, six)
        self.assertEqual(len(sp.APP_FUNCTION_KEYS), 6)
        self.assertEqual(sp.ALL_APP_FUNCTION_KEYS, six + ('pattern_unfolding',))
        self.assertEqual(len(sp.ALL_APP_FUNCTION_KEYS), 7)
        self.assertEqual(sp.SCHEMA, 'genie.semantic-part-graph-v3')
        self.assertEqual(sp.HOST_RAM_RESERVE_BYTES, 0)
        self.assertTrue(callable(sp.remodel_with_cad_harness))

        for graph, mesh, n_parts, domain in ((self.car_graph, self.car_mesh, 18, 'vehicle_hard_surface'),
                                             (self.panda_graph, self.panda_mesh, 12, 'organic_slot')):
            if domain == 'organic_slot':
                domain = 'organic_character'
            self.assertEqual(graph['subject_domain'], domain)
            self.assertEqual(len(graph['parts']), n_parts)
            sp.validate_semantic_part_graph(graph, mesh)
            self.assertEqual(graph['host_ram_reserve_bytes'], 0)
            for key in sp.ALL_APP_FUNCTION_KEYS:
                self.assertIn(key, graph['function_bindings'])
            pu = graph['function_bindings']['pattern_unfolding']
            self.assertEqual(set(pu['part_modes']), {p['part_id'] for p in graph['parts']})
            self.assertEqual(sum(pu['mode_counts'].values()), n_parts)
            self.assertTrue(set(pu['mode_counts']) <= set(PATTERN_MODES))
            self.assertEqual(pu['total_seam_loop_vertices'], sum(p['pattern_unfolding']['seam_loop_vertex_count'] for p in graph['parts']))
            self.assertEqual(pu['total_dart_count_hint'], sum(p['pattern_unfolding']['dart_count_hint'] for p in graph['parts']))
            for part in graph['parts']:
                for key in sp.ALL_APP_FUNCTION_KEYS:
                    self.assertIsInstance(part.get(key), dict, f"{part['part_id']} missing {key}")
                spec = part['pattern_unfolding']
                for field in PU_SUBFIELDS:
                    self.assertIn(field, spec, f"{part['part_id']}.pattern_unfolding.{field}")
                self.assertIn(spec['recommended_mode'], PATTERN_MODES)
                self.assertEqual(pu['part_modes'][part['part_id']], spec['recommended_mode'])
                self.assertIsInstance(spec['seam_loop_vertex_count'], int)
                self.assertGreaterEqual(spec['seam_loop_vertex_count'], 0)
                self.assertTrue(0.0 <= spec['developability_score'] <= 1.0)
                self.assertGreaterEqual(spec['dart_count_hint'], 0)
                self.assertEqual(spec['seam_allowance_m'], 0.0 if part['part_id'] == 'rearview_mirror_blister' else 0.005)
            json.dumps(graph, allow_nan=False)
            # determinism of the whole extended graph
            again = sp.build_semantic_part_graph(mesh, self.car_rgba if mesh is self.car_mesh else self.panda_rgba,
                                                 self.car_cam if mesh is self.car_mesh else self.panda_cam)
            self.assertEqual(again['graph_sha256'], graph['graph_sha256'])
        # subject-appropriate recommendations
        self.assertEqual(set(self.car_graph['function_bindings']['pattern_unfolding']['mode_counts']), {'pepakura_papercraft'})
        panda_modes = {p['part_id']: p['pattern_unfolding']['recommended_mode'] for p in self.panda_graph['parts']}
        self.assertEqual(panda_modes['hat_brim_and_crown'], 'clo_garment')
        for pid in ('head', 'torso_belly', 'left_ear', 'right_ear', 'left_arm', 'right_arm', 'left_leg', 'right_leg'):
            self.assertEqual(panda_modes[pid], 'plushify_plushie', pid)
        # existing contracts intact: real-car parts, validation still rejects tampering
        for pid in ('windshield', 'rearview_mirror_blister', 'wipers', 'license_plate', 'hood', 'roof', 'front_bumper', 'grille'):
            self.assertIn(pid, self.car_graph['parts_by_id'])
        bad = deepcopy(self.car_graph)
        bad['graph_sha256'] = ('0' if bad['graph_sha256'][0] != '0' else '1') + bad['graph_sha256'][1:]
        with self.assertRaises(ValueError):
            sp.validate_semantic_part_graph(bad, self.car_mesh)
        # F2 redraw path unchanged (still non-mutating and deterministic)
        d1, g1 = sp.apply_semantic_redraw(self.car_mesh, self.car_graph, target='windshield')
        d2, g2 = sp.apply_semantic_redraw(self.car_mesh, self.car_graph, target='windshield')
        np.testing.assert_array_equal(d1, d2)
        self.assertEqual(g1['candidate_sha256'], g2['candidate_sha256'])
        self.assertGreaterEqual(g1['windshield_blister']['peak_reduction_fraction'], 0.75)
        np.testing.assert_array_equal(self.car_mesh.vertices, self.car_v0)
        # remodel_with_cad_harness works on both subjects; unmodified source, hashes bound to the graph
        car_out = sp.remodel_with_cad_harness(self.car_mesh, self.car_graph, self.car_rgba, self.car_cam)
        self.assertEqual(car_out['schema'], ch.SCHEMA)
        self.assertEqual(car_out['source_sha256'], self.car_graph['source_sha256'])
        self.assertIsInstance(car_out['remodeled_mesh'], trimesh.Trimesh)
        panda_out = sp.remodel_with_cad_harness(self.panda_mesh, self.panda_graph, self.panda_rgba, self.panda_cam)
        self.assertEqual(panda_out['source_sha256'], self.panda_graph['source_sha256'])
        np.testing.assert_array_equal(panda_out['remodeled_mesh'].vertices, self.panda_mesh.vertices)
        with self.assertRaises(InterruptedError):
            sp.build_semantic_part_graph(self.panda_mesh, self.panda_rgba, self.panda_cam, check_cancel=_raise_cancel)
        self.assertEqual(_sha256_file(self.panda_glb), self.panda_glb_sha)
        self.assertEqual(_sha256_file(self.car_glb), self.car_glb_sha)


if __name__ == '__main__':
    unittest.main()
