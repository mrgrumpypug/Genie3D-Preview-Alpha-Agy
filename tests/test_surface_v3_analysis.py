"""Stage-1 behavior on small CPU fixtures; RAM telemetry cannot gate it."""
from dataclasses import replace
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

from genie3d_api.surfaces.analysis_v3 import AnalysisConfig, analyze, geometry_hash, map_to_source
from genie3d_api.surfaces.features_v2 import recover_target
from scripts.diagnostics.surface_v2_features_verify import boss, organic
from scripts.diagnostics.surface_v3_analysis_verify import write_case, preview


CONFIG = replace(AnalysisConfig(), descriptor_samples=64, detector_samples=2048)


class AnalysisTests(unittest.TestCase):
    def test_noisy_boss_is_recognized_without_changing_geometry_or_legacy_output(self):
        source = boss(); rng = np.random.default_rng(43)
        source.vertices += rng.normal(0, max(source.extents) * .006, (len(source.vertices), 1)) * source.vertex_normals
        vertices, faces = source.vertices.copy(), source.faces.copy()
        legacy, before = recover_target(source, seed=43)
        report = analyze(source, replace(CONFIG, seed=43))
        again = analyze(source, replace(CONFIG, seed=43))
        after_mesh, after = recover_target(source, seed=43)
        self.assertEqual(json.dumps(report, sort_keys=True, allow_nan=False), json.dumps(again, sort_keys=True, allow_nan=False))
        np.testing.assert_array_equal(source.vertices, vertices); np.testing.assert_array_equal(source.faces, faces)
        np.testing.assert_array_equal(legacy.vertices, after_mesh.vertices); self.assertEqual(before, after)
        cylinders = [f for f in report['features'] if f['kind'] == 'cylinder']
        self.assertTrue(cylinders); self.assertTrue(any(f['kind'] == 'plane' for f in report['features']))
        self.assertLess(min(abs(f['radius'] - .45) for f in cylinders), .02)
        self.assertTrue(report['curves']); self.assertFalse(report['accepted'])
        self.assertTrue(all(f['policy'] == 'preserve' and f['uncertainty']['calibrated_probability'] is None for f in report['features']))

    def test_source_anchor_barycentrics_reconstruct_exact_source_positions(self):
        source = trimesh.creation.icosphere(subdivisions=1)
        report = analyze(source, CONFIG)
        for anchor in report['multiscale']['source_anchors']:
            point = np.asarray(anchor['barycentric']) @ source.triangles[anchor['source_face']]
            np.testing.assert_array_equal(point, source.vertices[anchor['source_vertex']])
        radii = [s['radius_fraction'] for s in report['multiscale']['scales']]
        self.assertEqual(radii, list(CONFIG.spatial_radii))

    def test_open_boundary_is_recorded_and_never_closed(self):
        source = trimesh.Trimesh([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], [[0, 1, 2], [0, 2, 3]], process=False)
        identity = geometry_hash(source.vertices, source.faces)
        report = analyze(source, CONFIG)
        self.assertEqual(len(report['edges']['boundary_edges']), 4)
        self.assertEqual(len(report['edges']['boundary_chains']), 1)
        self.assertEqual(report['edges']['boundary_chains'][0][0], report['edges']['boundary_chains'][0][-1])
        self.assertEqual(report['protected_vertices'], [0, 1, 2, 3])
        self.assertEqual(geometry_hash(source.vertices, source.faces), identity)

    def test_sharp_box_and_disconnected_coplanar_regions_remain_source_scoped(self):
        self.assertTrue(analyze(trimesh.creation.box(), CONFIG)['edges']['sharp_chains'])
        points = [[x / 8, y / 8, 0] for y in range(9) for x in range(9)]
        faces = []
        for y in range(8):
            for x in range(8):
                i = y * 9 + x; faces += [[i, i + 1, i + 10], [i, i + 10, i + 9]]
        a = trimesh.Trimesh(points, faces, process=False); b = a.copy(); b.apply_translation([3, 0, 0])
        source = trimesh.util.concatenate([a, b]); report = analyze(source, CONFIG)
        self.assertEqual(report['source']['components'], 2)
        self.assertEqual(len(report['features']), 2)
        for feature in report['features']:
            ids = np.array(feature['source_vertices'])
            self.assertTrue((ids < len(a.vertices)).all() or (ids >= len(a.vertices)).all())
            self.assertTrue(feature['source_faces'])

    def test_translation_and_uniform_scale_retain_geometric_hypotheses(self):
        source = boss(); other = source.copy(); other.apply_scale(7.); other.apply_translation([8., -12., 5.])
        original, moved = analyze(source, CONFIG), analyze(other, CONFIG)
        self.assertEqual([f['kind'] for f in original['features']], [f['kind'] for f in moved['features']])
        for a, b in zip(original['features'], moved['features']):
            self.assertEqual(a['source_vertices'], b['source_vertices'])
            if a['kind'] == 'cylinder':
                self.assertAlmostEqual(a['radius'] * 7, b['radius'], places=8)

    def test_topology_local_descriptors_exclude_nearby_disconnected_sheet(self):
        points = [[x / 8, y / 8, 0] for y in range(9) for x in range(9)]
        faces = []
        for y in range(8):
            for x in range(8):
                i = y * 9 + x; faces += [[i, i + 1, i + 10], [i, i + 10, i + 9]]
        a = trimesh.Trimesh(points, faces, process=False); b = a.copy(); b.faces = b.faces[:, ::-1]; b.apply_translation([0, 0, .001])
        source = trimesh.util.concatenate([a, b])
        report = analyze(source, replace(CONFIG, spatial_radii=(.2 / 3, .09)))
        self.assertTrue(report['multiscale']['opposite_sheet_risk_vertices'])
        self.assertTrue(any(row['excluded_nearby_vertices'] for scale in report['multiscale']['scales'] for row in scale['samples']))

    def test_organic_control_does_not_become_an_accepted_primitive(self):
        source = organic()
        report = analyze(source, CONFIG)
        self.assertFalse(report['accepted']); self.assertEqual(report['policy'], 'preserve')
        self.assertFalse(any(f['kind'] == 'cylinder' for f in report['features']))
        self.assertTrue(report['unknown_vertices'])

    def test_mapping_rejects_equally_plausible_sheets_and_normal_can_disambiguate(self):
        p = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, .002], [1, 0, .002], [0, 1, .002]])
        source = trimesh.Trimesh(p, [[0, 1, 2], [3, 5, 4]], process=False)
        query = [[.2, .2, .001]]
        result = map_to_source(source, query, config=CONFIG)
        self.assertEqual(result[0]['reason'], 'ambiguous source sheets')
        result = map_to_source(source, query, [[0, 0, 1]], config=CONFIG)
        self.assertEqual(result[0]['status'], 'mapped'); self.assertEqual(result[0]['source_face'], 0)
        np.testing.assert_allclose(np.asarray(result[0]['barycentric']) @ source.triangles[0], [.2, .2, 0])

    def test_mapping_does_not_invent_distant_or_incompatible_correspondence(self):
        source = trimesh.Trimesh([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]], process=False)
        self.assertEqual(map_to_source(source, [[20, 20, 20]], config=CONFIG)[0]['status'], 'preserve')
        self.assertEqual(map_to_source(source, [[.2, .2, 0]], [[0, 0, -1]], config=CONFIG)[0]['status'], 'preserve')

    def test_mapping_distinguishes_disconnected_face_fans_sharing_one_vertex(self):
        source = trimesh.Trimesh([[0, 0, 0], [1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]],
                                 [[0, 1, 2], [0, 3, 4]], process=False)
        result = map_to_source(source, [[0, 0, 0]], config=CONFIG)
        self.assertEqual(result[0]['reason'], 'ambiguous source sheets')

    def test_stage1_artifacts_preserve_source_and_reject_stale_report(self):
        source = boss(); rng = np.random.default_rng(43)
        source.vertices += rng.normal(0, max(source.extents) * .006, (len(source.vertices), 1)) * source.vertex_normals
        report = analyze(source, replace(CONFIG, seed=43))
        with tempfile.TemporaryDirectory() as temporary:
            # Optional durable unit evidence; no real-object quality claim.
            root = Path(os.environ.get('GENIE_SURFACE_V3_TEST_ARTIFACTS', temporary))
            root.mkdir(parents=True, exist_ok=True)
            case = write_case(root, 'noisy-boss', source, report)
            with np.load(root / 'noisy-boss/source.npz', allow_pickle=False) as stored:
                np.testing.assert_array_equal(stored['vertices'], source.vertices)
                np.testing.assert_array_equal(stored['faces'], source.faces)
            stale = dict(report, source=dict(report['source'], geometry_sha256='0' * 64))
            with self.assertRaisesRegex(ValueError, 'identity mismatch'):
                write_case(root, 'stale', source, stale)
            (root / 'report.json').write_text(json.dumps(dict(status='unit-fixture-evidence', cases=[case],
                qualification='CPU unit fixture on actual host; no RAM admission cutoff and no real-object quality qualification.',
                accepted=False)), encoding='utf-8')
            preview(root, ['noisy-boss'])
            self.assertTrue((root / 'preview.png').is_file())

    def test_mapping_dense_candidate_budget_fails_closed(self):
        base = trimesh.Trimesh([[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 1, 2]], process=False)
        source = trimesh.util.concatenate([base] * 257)
        self.assertEqual(map_to_source(source, [[.2, .2, 0]], config=CONFIG)[0]['reason'], 'mapping candidate budget')

    def test_cancellation_and_low_reported_ram_leave_source_unchanged(self):
        source = trimesh.creation.box(); identity = geometry_hash(source.vertices, source.faces)
        def cancel():
            raise RuntimeError('test cancellation')
        with self.assertRaisesRegex(RuntimeError, 'cancellation'):
            analyze(source, CONFIG, check_cancel=cancel)
        with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
            self.assertEqual(analyze(source, CONFIG)['source']['geometry_sha256'], identity)
        self.assertEqual(geometry_hash(source.vertices, source.faces), identity)

    def test_invalid_geometry_and_budget_fail_before_analysis(self):
        source = trimesh.creation.box()
        with self.assertRaisesRegex(ValueError, 'budgets'):
            analyze(source, replace(CONFIG, maximum_faces=1))
        with self.assertRaises(ValueError):
            analyze(source, replace(CONFIG, spatial_radii=(.02, .01)))
        bad = source.copy(); bad.vertices[0] = [np.nan, 0, 0]
        with self.assertRaises(ValueError):
            analyze(bad, CONFIG)
        with self.assertRaises(ValueError):
            analyze(source, CONFIG, source_bytes_sha256='../bad')

    def test_hash_changes_with_connectivity_and_vertex_order(self):
        source = trimesh.creation.box(); identity = geometry_hash(source.vertices, source.faces)
        self.assertNotEqual(identity, geometry_hash(source.vertices[::-1], source.faces))
        self.assertNotEqual(identity, geometry_hash(source.vertices, source.faces[:, ::-1]))


if __name__ == '__main__':
    unittest.main()
