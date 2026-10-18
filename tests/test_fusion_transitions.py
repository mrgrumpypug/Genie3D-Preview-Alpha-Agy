import unittest
from unittest.mock import patch
import numpy as np
import trimesh
from genie3d_api.fusion_transitions import propose_transition


class LocalTransitionTests(unittest.TestCase):
    def test_exterior_detail_is_pinned_and_motion_is_bounded(self):
        mesh = trimesh.creation.icosphere(subdivisions=3)
        # Artificial local ridge; preserve an unrelated asymmetric feature.
        selected = mesh.vertices[:, 0] > .92
        mesh.vertices[selected, 0] += .04
        mesh.vertices[mesh.vertices[:, 0] < -.92, 1] += .035
        caps = np.all(selected[mesh.faces], axis=1)
        original = mesh.vertices.copy()
        result, report = propose_transition(mesh, caps)
        self.assertEqual(report['status'], 'proposal')
        self.assertGreater(report['moved_vertices'], 0)
        self.assertTrue(report['exterior_unchanged'])
        np.testing.assert_array_equal(result.vertices[original[:, 0] < 0], original[original[:, 0] < 0])
        np.testing.assert_array_equal(result.faces, mesh.faces)
        self.assertTrue(result.is_watertight)
        self.assertLessEqual(report['max_displacement_fraction'], .006+1e-12)
        self.assertFalse(report['accepted'])

    def test_no_caps_does_not_smooth(self):
        mesh = trimesh.creation.icosphere(subdivisions=1)
        result, report = propose_transition(mesh, np.zeros(len(mesh.faces), bool))
        np.testing.assert_array_equal(mesh.vertices, result.vertices)
        self.assertEqual(report['status'], 'no_artificial_caps')

    def test_unconverged_solver_preserves_original(self):
        mesh = trimesh.creation.icosphere(subdivisions=1)
        caps = mesh.triangles_center[:, 0] > .8
        def unfinished(operator, rhs, **kwargs):
            return np.ones(operator.shape[1]), 7, kwargs['maxiter']
        with patch('genie3d_api.fusion_transitions.lsmr', side_effect=unfinished):
            result, report = propose_transition(mesh, caps)
        self.assertEqual(report['status'], 'solver_not_converged')
        np.testing.assert_array_equal(mesh.vertices, result.vertices)


if __name__ == '__main__':
    unittest.main()
