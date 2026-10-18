"""Complementary geometry, independent evidence and output provenance."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
import trimesh
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from genie3d_api.fusion_evidence import EvidenceBundle, render_depth, compute_support
from genie3d_api.fusion_assembly import assemble_surfaces, surface_scores


class AssemblyTests(unittest.TestCase):
    def fixture(self):
        first = trimesh.creation.icosphere(subdivisions=3, radius=.5)
        second = first.copy()
        first.vertices[:, 2] -= .13*np.clip((-first.vertices[:, 2]-.2)/.3, 0, 1)**2
        second.vertices[:, 2] += .13*np.clip((second.vertices[:, 2]-.2)/.3, 0, 1)**2
        truth = first.copy()
        truth.vertices[second.vertices[:, 2] > .2] = second.vertices[second.vertices[:, 2] > .2]
        k = np.array([[95., 0, 64], [0, 95., 64], [0, 0, 1]])
        front, back = np.eye(4), np.diag([-1., 1., -1., 1.])
        front[2, 3] = back[2, 3] = 2
        depth = np.stack([render_depth(truth, k, e, (128,128)) for e in (front,back)])
        evidence = EvidenceBundle(depth, np.stack([k]*2), np.stack([front,back]),
            np.ones_like(depth), depth>0, ['front','back'])
        return [first,second], compute_support(evidence)

    def test_complementary_parts_survive_without_base_connectivity(self):
        meshes, evidence = self.fixture()
        with tempfile.TemporaryDirectory() as folder, patch('psutil.virtual_memory', return_value=SimpleNamespace(available=4*1024**3)):
            result, report = assemble_surfaces(meshes,[0,1],evidence,folder,48)
            self.assertTrue((Path(folder)/'assembly-ownership.npz').is_file())
        self.assertTrue(result.is_watertight)
        self.assertTrue(report['accepted'])
        self.assertGreater(result.bounds[1,2], .6)
        self.assertLess(result.bounds[0,2], -.6)
        self.assertFalse(report['topology_preserved'])
        self.assertTrue(all(.2 < s < .8 for s in report['surface_area_shares']))
        self.assertGreater(len(result.faces),len(meshes[0].faces))

    def test_duplicate_photo_does_not_increase_support(self):
        meshes,evidence = self.fixture()
        evidence.source_ids=['same','same']
        _, support=surface_scores(meshes[0],0,evidence)
        self.assertLessEqual(support.max(),1)

    def test_cancellation_before_geometry_allocation(self):
        meshes,evidence=self.fixture()
        def cancel(): raise RuntimeError('cancelled')
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(RuntimeError,'cancelled'):
                assemble_surfaces(meshes,[0,1],evidence,folder,128,cancel)


if __name__=='__main__': unittest.main()
