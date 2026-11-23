"""Registration amendment: distinguish stationary scope and export collapse."""
import json
from pathlib import Path
import unittest
import numpy as np
import trimesh
from genie3d_api.surfaces import path_clearance_v3 as path

P=json.loads(Path('docs/agent/SURFACE_V3_STAGE5J_PROFILE.json').read_text())
A=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])


def pair_mesh(gap,movement):
    source=trimesh.Trimesh(np.r_[A,A+[0,0,gap]],[[0,1,2],[3,4,5]],process=False)
    candidate=trimesh.Trimesh(source.vertices+[0,0,movement],source.faces,process=False)
    return source,candidate


class ControlRegistrationTests(unittest.TestCase):
    def test_registered_factory_preserves_original_geometries_and_covers_export_semantics(self):
        from scripts.diagnostics.surface_v3_path_clearance_verify import controls
        values={row[0]:row for row in controls()}
        self.assertEqual(len(values),10)
        for name,expected in [('below-margin',True),('safe-margin',False),('moving-below-margin',False),('moving-representable-safe-gap',True)]:
            self.assertIs(values[name][-1],expected)
        for name in ['below-margin','safe-margin']:
            with np.load(Path('output/verification/surface-v3-stage5j-fixture-20261113-a/controls')/name/'source.npz',allow_pickle=False) as data:
                np.testing.assert_array_equal(data['vertices'],np.r_[values[name][1],values[name][2]])

    def test_oracle_metadata_serializes_numpy_extent_without_geometry_changes(self):
        from scripts.diagnostics.surface_v3_path_clearance_verify import oracle_evidence
        for error,expected in [(0.,True),(1e-8,False)]:
            value=oracle_evidence(error,None,np.float64(2.),True)
            self.assertIs(value['passed'],expected)
            self.assertEqual(json.loads(json.dumps(value,allow_nan=False)),value)

    def test_stationary_frontier_and_moving_below_margin_are_different(self):
        source,candidate=pair_mesh(1e-11,0.)
        stationary=path.both(source,candidate,P)
        self.assertTrue(stationary['passed'])
        self.assertTrue(all(not r['legacy']['inconclusive_face_pairs'] for r in stationary['receipts'].values()))
        source,candidate=pair_mesh(1e-11,1e-5)
        moving=path.both(source,candidate,P)
        self.assertFalse(moving['passed'])
        self.assertTrue(all(r['legacy']['inconclusive_face_pairs'] for r in moving['receipts'].values()))

    def test_export_collapse_and_representable_safe_gap_are_different(self):
        source,candidate=pair_mesh(1e-8,1.)
        value=path.both(source,candidate,P)
        self.assertTrue(value['receipts']['canonical']['passed']);self.assertFalse(value['receipts']['float32']['passed'])
        np.testing.assert_array_equal(candidate.vertices[:3].astype(np.float32),candidate.vertices[3:].astype(np.float32))
        source,candidate=pair_mesh(1e-8,1e-5)
        self.assertTrue(path.both(source,candidate,P)['passed'])


if __name__=='__main__':unittest.main()
