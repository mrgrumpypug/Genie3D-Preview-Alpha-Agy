import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import trimesh
from genie3d_api.surfaces.finish import finish_mesh,validate_request


class SurfaceFinishTests(unittest.TestCase):
    def test_missing_runtime_blocks_but_reported_low_ram_does_not(self):
        mesh=trimesh.creation.icosphere(subdivisions=1)
        for missing in (True,False):
            with tempfile.TemporaryDirectory() as directory, \
                 patch('genie3d_api.surfaces.finish.require_runtime',side_effect=RuntimeError('Missing worker') if missing else None,return_value={'python':'fixture'}), \
                 patch('psutil.virtual_memory') as memory, \
                 patch('genie3d_api.isolated_worker.run_isolated', return_value={'accepted':False,'executed':True,'reason':'fixture geometry rejection'}) as worker:
                memory.return_value.available=1024**3
                result,report=finish_mesh(mesh,Path(directory)/'surface')
                self.assertIs(result,mesh);self.assertFalse(report['accepted'])
                self.assertEqual(report['executed'],not missing)
                if missing:worker.assert_not_called()
                else:worker.assert_called_once()
                self.assertTrue((Path(directory)/'surface/original.glb').is_file())

    def test_cancellation_propagates_and_mutual_options_do_not_start_workers(self):
        def cancel():raise RuntimeError('cancelled')
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(RuntimeError,'cancelled'):
                finish_mesh(trimesh.creation.box(),Path(directory)/'surface',check_cancel=cancel)
        with self.assertRaisesRegex(ValueError,'not both'):validate_request(True,True)
        with patch('genie3d_api.surfaces.finish.require_runtime',side_effect=RuntimeError('Missing worker')):
            with self.assertRaisesRegex(RuntimeError,'Missing worker'):validate_request(True,False)


if __name__=='__main__':unittest.main()
