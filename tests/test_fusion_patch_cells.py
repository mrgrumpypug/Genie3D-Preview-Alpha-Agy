"""Run with the isolated geometry runtime; no models or image inputs."""
import json
from pathlib import Path
import shutil
import sys
import unittest
import uuid
from unittest.mock import patch
from types import SimpleNamespace

import trimesh

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from genie3d_api.fusion_patch_cells import cut_cells
from genie3d_api.error_formatter import ReconstructionResourceError


class DirectCutsTests(unittest.TestCase):
    def test_low_reported_memory_does_not_block_geometry(self):
        with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=512*1024**2)):
            mesh, report = self.assemble(1.)
            self.assertTrue(mesh.is_watertight)
            self.assertTrue(report['accepted'])

    def assemble(self, second_scale):
        # Repo-local fixture directory with inherited permissions: system
        # %TEMP% (and its 0o700 mkdtemp DACL) is not writable for child
        # interpreters under restricted sandboxes.
        root=Path(__file__).resolve().parents[1]/'.test-tmp'/('cells-'+uuid.uuid4().hex[:8])
        root.mkdir(parents=True)
        try:
            for index,scale in enumerate((1.,second_scale)):
                trimesh.creation.box(extents=[scale]*3).export(root/f'{index}.glb')
            spec={'center':[0,0,0],'resolution':384,'candidates':[
                {'path':'0.glb','source_index':0,'direction':[1,0,0],'quality':1},
                {'path':'1.glb','source_index':1,'direction':[-1,0,0],'quality':1}]}
            (root/'spec.json').write_text(json.dumps(spec))
            report=cut_cells(root/'spec.json')
            mesh=trimesh.load(root/'assembled-cells.glb',force='mesh',process=False)
            return mesh,report
        finally:
            shutil.rmtree(root,ignore_errors=True)

    def test_matching_regions_join_without_exposed_caps(self):
        mesh,report=self.assemble(1.)
        self.assertTrue(mesh.is_watertight)
        self.assertEqual(report['components'],1)
        self.assertTrue(report['accepted'])
        self.assertAlmostEqual(mesh.volume,1.)
        self.assertLess(report['exposed_cut_area_fraction'],1e-6)

    def test_closed_but_stepped_join_is_not_accepted(self):
        mesh,report=self.assemble(.8)
        self.assertTrue(mesh.is_watertight)
        self.assertEqual(report['components'],1)
        self.assertFalse(report['accepted'])
        self.assertTrue(report['seam_review_required'])
        self.assertGreater(report['exposed_cut_area_fraction'],.001)


if __name__=='__main__':
    unittest.main()
