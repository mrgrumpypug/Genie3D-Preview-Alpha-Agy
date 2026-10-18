import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import trimesh
from genie3d_api.cadfit_finish import finish_mesh, validate_fit


class FitGeometryTests(unittest.TestCase):
    def test_identical_mesh_and_small_planar_correction_pass(self):
        mesh = trimesh.creation.box()
        result = validate_fit(mesh, mesh.copy())
        self.assertLess(result['sampled_surface_max'], 1e-12)
        proposal = mesh.copy()
        proposal.vertices[0, 0] += .0005
        self.assertLess(validate_fit(mesh, proposal)['sampled_surface_max'], .002)

    def test_large_shift_open_mesh_and_component_loss_rejected(self):
        mesh = trimesh.creation.box()
        shifted = mesh.copy()
        shifted.apply_translation([.02, 0, 0])
        opened = trimesh.Trimesh(mesh.vertices, mesh.faces[:-1], process=False)
        other = mesh.copy()
        other.apply_translation([2, 0, 0])
        for original, proposal in ((mesh, shifted), (mesh, opened),
                                   (trimesh.util.concatenate([mesh, other]), mesh)):
            with self.subTest(faces=len(proposal.faces)), self.assertRaises(ValueError):
                validate_fit(original, proposal)

    def test_internal_detail_loss_rejected_despite_matching_bounds(self):
        mesh = trimesh.creation.box()
        # A local inward dent leaves the overall bounds intact.
        mesh = mesh.subdivide().subdivide()
        proposal = mesh.copy()
        index = np.argmin(np.linalg.norm(proposal.vertices - [.5, 0, 0], axis=1))
        proposal.vertices[index, 0] -= .03
        with self.assertRaises(ValueError):
            validate_fit(mesh, proposal)


class FinishTests(unittest.TestCase):
    def run_fit(self, worker, *, evidence=None, cancel=lambda: None):
        mesh = trimesh.creation.box()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'finish'
            with patch('psutil.virtual_memory', return_value=type('Memory', (), {'available': 4*1024**3})()), \
                 patch('genie3d_api.isolated_worker.run_isolated', side_effect=worker) as run:
                result, report = finish_mesh(mesh, root, evidence=evidence, check_cancel=cancel)
            self.assertTrue((root / 'original.glb').is_file())
            self.assertEqual(json.loads((root / 'finish.json').read_text())['accepted'], report['accepted'])
            return mesh, result, report, run

    @staticmethod
    def worker(_target, **kwargs):
        root = Path(kwargs['args'][2])
        root.mkdir()
        trimesh.creation.box().export(root / 'cadfit-restored.glb')
        return dict(status='completed_pending_geometry_review', geometry_validation={'sampled_surface_max': 0})

    def test_accepted_fit_uses_separate_mesh_and_bounded_worker(self):
        mesh, result, report, run = self.run_fit(self.worker)
        self.assertTrue(report['accepted'])
        self.assertTrue(report['executed'])
        self.assertEqual(report['execution'], 'completed')
        self.assertIsNot(mesh, result)
        self.assertEqual(run.call_args.kwargs['timeout_s'], 600)
        self.assertEqual(run.call_args.kwargs['kwargs'], {'workers': 1, 'validate_output': True})

    def test_failed_worker_retains_original(self):
        mesh, result, report, _ = self.run_fit(RuntimeError('deadline exceeded'))
        self.assertIs(mesh, result)
        self.assertFalse(report['accepted'])
        self.assertIn('deadline', report['reason'])
        self.assertIsNone(report['executed'])
        self.assertTrue(report['worker_dispatch_attempted'])

    def test_photo_regression_retains_original(self):
        with patch('genie3d_api.fusion_evidence.evaluate_mesh', return_value={'views': []}), \
             patch('genie3d_api.fusion_evidence.refinement_accepted', return_value=False):
            mesh, result, report, _ = self.run_fit(self.worker, evidence=object())
        self.assertIs(mesh, result)
        self.assertIn('photographic', report['reason'])

    def test_cancel_propagates(self):
        def cancel():
            raise RuntimeError('cancel requested')
        with self.assertRaisesRegex(RuntimeError, 'cancel requested'):
            self.run_fit(self.worker, cancel=cancel)

    def test_memory_reserve_blocks_worker(self):
        mesh = trimesh.creation.box()
        with tempfile.TemporaryDirectory() as directory, \
             patch('psutil.virtual_memory', return_value=type('Memory', (), {'available': 1024**3})()), \
             patch('genie3d_api.isolated_worker.run_isolated') as run:
            result, report = finish_mesh(mesh, Path(directory) / 'finish')
        self.assertIs(mesh, result)
        self.assertIn('reserve', report['reason'])
        self.assertFalse(report['executed'])
        self.assertEqual(report['execution'], 'not_started')
        run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
