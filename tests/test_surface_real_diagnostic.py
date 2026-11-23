"""Real-source diagnostic contracts, independent of a successful geometry fit."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import trimesh
from scripts.diagnostics import surface_v3_real_verify as real


class RealDiagnosticTests(unittest.TestCase):
    def source(self):
        a = trimesh.creation.icosphere(subdivisions=1)
        b = trimesh.creation.icosphere(subdivisions=0); b.apply_translation([4, 0, 0])
        return trimesh.util.concatenate([a, b])

    def test_component_maps_cover_original_order_without_changing_source(self):
        source = self.source(); points = source.vertices.copy(); faces = source.faces.copy()
        maps = real.component_maps(source)
        self.assertEqual(len(maps), 2); self.assertTrue(real.validate_maps(source, maps))
        self.assertTrue(np.array_equal(np.sort(np.concatenate([m['vertices'] for m in maps])), np.arange(len(points))))
        self.assertTrue(np.array_equal(np.sort(np.concatenate([m['faces'] for m in maps])), np.arange(len(faces))))
        for m in maps:
            self.assertTrue(m['closed_oriented'])
            self.assertTrue(np.array_equal(m['vertices'][m['local_faces']], faces[m['faces']]))
        self.assertTrue(np.array_equal(points, source.vertices)); self.assertTrue(np.array_equal(faces, source.faces))

    def test_incomplete_reordered_or_changed_maps_reject(self):
        source = self.source(); maps = real.component_maps(source)
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            real.validate_maps(source, maps[:1])
        for key in ('vertices', 'faces', 'local_faces', 'geometry_sha256'):
            broken = deepcopy(maps)
            broken[0][key] = '0'*64 if key == 'geometry_sha256' else broken[0][key][::-1]
            with self.assertRaisesRegex(ValueError, 'Stale'):
                real.validate_maps(source, broken)
        changed = source.copy(); changed.vertices[0, 0] += .01
        with self.assertRaisesRegex(ValueError, 'Stale'):
            real.validate_maps(changed, maps)

    def test_unreferenced_vertices_reject_instead_of_dropping(self):
        source = self.source()
        mesh = trimesh.Trimesh(np.vstack([source.vertices, [9, 9, 9]]), source.faces, process=False)
        with self.assertRaisesRegex(ValueError, 'every source vertex'):
            real.component_maps(mesh)

    def test_manual_box_can_only_narrow_prior_permissions(self):
        source = self.source(); permitted = list(range(20))
        case = dict(minimum=[0, 0, 0], maximum=[1, 1, 1])
        ann = real.annotation_for(source, case, permitted)
        self.assertEqual(ann['allowed_vertices'], permitted)
        self.assertEqual(ann['protected_vertices'], list(range(20, len(source.vertices))))
        for low, high in (([0, 0, 0], [2, 1, 1]), ([1, 0, 0], [0, 1, 1]), ([np.nan, 0, 0], [1, 1, 1])):
            with self.assertRaisesRegex(ValueError, 'Invalid manual'):
                real.annotation_for(source, dict(minimum=low, maximum=high))

    def test_folded_chart_diagnostic_does_not_approve_projection(self):
        source = trimesh.creation.icosphere(subdivisions=1); ids = np.arange(len(source.vertices))
        record = real.chart_diagnostics(source, ids, np.eye(4))
        self.assertGreater(record['positive'], 0); self.assertGreater(record['negative'], 0)
        with self.assertRaises(ValueError):
            real.rep.mapping(source, ids, np.eye(4), 8)

    def test_frozen_asset_and_code_changes_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); (root/'asset').write_bytes(b'original')
            manifest = dict(schema='genie.real-chart-fixture', version=1, assets_sha256={'asset': real.sha(root/'asset')}, code_sha256={})
            real.write(root/'fixture.json', manifest); self.assertEqual(real.load_fixture(root), manifest)
            (root/'asset').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'asset changed'):
                real.load_fixture(root)
            (root/'asset').write_bytes(b'original'); manifest['code_sha256'] = {'scripts/diagnostics/surface_v3_real_verify.py': '0'*64}
            real.write(root/'fixture.json', manifest)
            with self.assertRaisesRegex(ValueError, 'code changed'):
                real.load_fixture(root)

    def test_actual_allocation_failure_propagates(self):
        with patch.object(real, 'coo_matrix', side_effect=MemoryError('actual allocation')):
            with self.assertRaises(MemoryError):
                real.component_maps(self.source())

    def run_setup(self, root):
        fixture = root/'fixture'; folder = fixture/'car'; folder.mkdir(parents=True)
        self.source().export(folder/'source.glb')
        for name in ('engine', 'representation', 'projection'):
            real.write(fixture/f'{name}-profile.json', {})
        camera = real.look_at_camera([0, 0, 12], [0, 0, 0], 32, 32)
        real.write(folder/'camera.json', camera.to_dict())
        return fixture, dict(name='car-test', object='car', minimum=[0, 0, 0], maximum=[1, 1, 1], frame=np.eye(4).tolist())

    def test_invalid_input_delivers_exact_bytes_without_fitting_or_approval(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); fixture, case = self.run_setup(root)
            with patch.object(real.intent, 'load', return_value=SimpleNamespace(graph={'test': True})), patch.object(real, 'views'), patch.object(real.fidelity_v3, 'fit') as fit:
                result = real.run_case(fixture, root/'run', case, {'objects': {'car': {'valid_input': False}}})
            fit.assert_not_called()
            self.assertEqual(result['stage'], 'input'); self.assertIn('input audit', result['abstention'])
            self.assertFalse(result['real_quality_approved']); self.assertFalse(result['product_approved'])
            self.assertTrue(result['delivered_original_bytes_exact'])
            self.assertEqual((root/'run/delivered.glb').read_bytes(), (fixture/'car/source.glb').read_bytes())

    def test_allocation_failure_is_not_a_geometric_abstention(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); fixture, case = self.run_setup(root)
            with patch.object(real.intent, 'load', return_value=SimpleNamespace(graph={'test': True})), patch.object(real.rep, '_permissions', side_effect=MemoryError('allocator')):
                with self.assertRaises(MemoryError):
                    real.run_case(fixture, root/'run', case, {'objects': {'car': {'valid_input': True}}})


if __name__ == '__main__':
    unittest.main()
