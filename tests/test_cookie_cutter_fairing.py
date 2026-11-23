import unittest
import numpy as np

from genie3d_api.cookie_cutter_fairing import fit_detail_chain, resample, distance_to_path


class DetailFairingTests(unittest.TestCase):
    def test_noise_on_a_straight_run_becomes_a_line_with_fixed_endpoints(self):
        x = np.arange(160, dtype=float)
        points = np.column_stack((x, 40 + .6 * np.sin(x * .9)))
        fitted = fit_detail_chain(points.tolist(), False)
        self.assertEqual(len(fitted), 2)
        np.testing.assert_allclose(fitted[[0, -1]], points[[0, -1]], atol=1e-5)
        self.assertLess(distance_to_path(points, fitted, False), 1.5)

    def test_fairing_reduces_ripple_without_flattening_the_broad_curve(self):
        x = np.arange(220, dtype=float)
        intended = 20 * np.sin(x / 70)
        points = np.column_stack((x, intended + np.sin(x / 3)))
        fitted = fit_detail_chain(points.tolist(), False)
        dense = resample(fitted, False, 1)
        before = np.sqrt(np.mean((points[:, 1] - intended) ** 2))
        after = np.sqrt(np.mean((dense[:, 1] - 20 * np.sin(dense[:, 0] / 70)) ** 2))
        self.assertLess(after, before * .55)
        self.assertGreater(np.ptp(fitted[:, 1]), 15, 'the intended arc must remain')
        np.testing.assert_allclose(fitted[[0, -1]], points[[0, -1]], atol=1e-5)
        self.assertLessEqual(distance_to_path(points, fitted, False), 2)
        self.assertLessEqual(distance_to_path(fitted, points, False), 2)

    def test_real_clothing_corner_and_closed_rectangle_remain_sharp(self):
        corner = [[x, 20] for x in range(10, 51)] + [[50, y] for y in range(21, 71)]
        fitted = fit_detail_chain(corner, False)
        np.testing.assert_allclose(fitted, [[10, 20], [50, 20], [50, 70]])
        rectangle = [[x, 0] for x in range(51)] + [[50, y] for y in range(1, 31)]
        rectangle += [[x, 30] for x in range(49, -1, -1)] + [[0, y] for y in range(29, -1, -1)]
        fitted = fit_detail_chain(rectangle, True)
        self.assertEqual(len(fitted), 4)
        self.assertEqual({tuple(p) for p in fitted}, {(0, 0), (50, 0), (50, 30), (0, 30)})

    def test_noisy_oval_is_fitted_without_changing_winding_or_opening_a_loop(self):
        phase = np.linspace(0, 2 * np.pi, 180, endpoint=False)
        noise = 1 + .012 * np.sin(phase * 13)
        points = np.column_stack((25 * np.cos(phase), 10 * np.sin(phase))) * noise[:, None]
        chain = np.vstack((points, points[0]))
        fitted = fit_detail_chain(chain.tolist(), True)
        radial_error = np.abs(np.sqrt((fitted[:, 0] / 25) ** 2 + (fitted[:, 1] / 10) ** 2) - 1)
        self.assertLess(float(radial_error.max()), .003)
        self.assertGreater(np.sum(fitted[:, 0] * np.roll(fitted[:, 1], -1) - np.roll(fitted[:, 0], -1) * fitted[:, 1]), 0)
        self.assertGreaterEqual(len(fitted), 12)
        self.assertFalse(np.array_equal(fitted[0], fitted[-1]))

    def test_almost_closed_oval_keeps_its_real_endpoint_gap(self):
        phase = np.linspace(.2, 2 * np.pi - .2, 180)
        points = np.column_stack((25 * np.cos(phase), 10 * np.sin(phase)))
        fitted = fit_detail_chain(points.tolist(), False)
        np.testing.assert_allclose(fitted[[0, -1]], points[[0, -1]], atol=1e-5)
        self.assertGreater(np.linalg.norm(fitted[0] - fitted[-1]), 3)
        self.assertLessEqual(distance_to_path(points, fitted, False), 2)


if __name__ == '__main__': unittest.main()
