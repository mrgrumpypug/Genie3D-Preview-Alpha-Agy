"""Verify detail-loss diagnostics against known signal changes."""
import unittest
import numpy as np
from scripts.diagnostics.surface_v2_relief_verify import retention


class ReliefDiagnosticTests(unittest.TestCase):
    def test_half_height_relief_is_measured_as_half_response(self):
        x,y=np.meshgrid(np.linspace(-1,1,48),np.linspace(-1,1,48))
        plane=.2*x+.3*y
        # A complete depth signal, including its baseline, is halved so the
        # metric has an exact reference rather than a threshold tuned to data.
        source=plane+.03*np.exp(-(x*x+y*y)/.04)
        report=retention(source,source*.5,2.)
        self.assertAlmostEqual(report['source_aligned_relief_response'],.5)
        self.assertAlmostEqual(report['relief_correlation'],1.)
        self.assertGreater(report['relief_rmse_fraction'],0.)

    def test_identical_geometry_has_unit_response_and_zero_error(self):
        x,y=np.meshgrid(np.linspace(-1,1,48),np.linspace(-1,1,48))
        source=.03*np.exp(-(x*x+y*y)/.04)
        report=retention(source,source.copy(),2.)
        self.assertAlmostEqual(report['source_aligned_relief_response'],1.)
        self.assertEqual(report['depth_rmse_fraction'],0.)
        self.assertEqual(report['relief_rmse_fraction'],0.)

    def test_missing_surface_cannot_be_interpolated_into_a_pass(self):
        source=np.ones((48,48));candidate=source.copy();candidate[20,20]=np.nan
        with self.assertRaisesRegex(ValueError,'missing depth'):retention(source,candidate,2.)


if __name__=='__main__':unittest.main()
