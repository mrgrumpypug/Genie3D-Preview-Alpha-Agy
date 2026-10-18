"""Disk ownership and unchanged assembly preparation, without inference."""
import json
from pathlib import Path
import tempfile
import unittest
import weakref
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import trimesh
from genie3d_api.fusion_buffers import DiskMeshes, save_geometry, load_geometry
from genie3d_api.fusion_patch_cells import assemble_cells


class DiskBufferTests(unittest.TestCase):
    def test_lossless_geometry_and_no_retained_loaded_mesh(self):
        with tempfile.TemporaryDirectory() as directory:
            mesh = trimesh.creation.box()
            mesh.vertices += np.array([.123456789123, .234567891234, .345678912345])
            mesh.visual.vertex_colors = [30, 60, 90, 255]
            path = save_geometry(Path(directory)/'mesh.npz', mesh)
            sequence = DiskMeshes([path]*20)
            loaded = sequence[0]
            np.testing.assert_array_equal(loaded.vertices, mesh.vertices)
            np.testing.assert_array_equal(loaded.faces, mesh.faces)
            np.testing.assert_array_equal(loaded.visual.vertex_colors, mesh.visual.vertex_colors)
            owner = weakref.ref(loaded)
            del loaded
            import gc
            gc.collect()
            self.assertIsNone(owner())
            self.assertEqual(len(sequence), 20)
            with self.assertRaises(FileExistsError):
                save_geometry(path, mesh)
            with patch('genie3d_api.fusion_buffers.load_geometry', wraps=load_geometry) as loader:
                sequence[17]
                self.assertEqual(loader.call_count, 1)

    def test_texture_material_survives_buffer(self):
        with tempfile.TemporaryDirectory() as directory:
            mesh = trimesh.creation.box()
            mesh.visual = trimesh.visual.TextureVisuals(uv=np.zeros((len(mesh.vertices), 2)),
                material=trimesh.visual.material.PBRMaterial(baseColorFactor=[20,40,60,255]))
            loaded = load_geometry(save_geometry(Path(directory)/'mesh.npz', mesh))
            np.testing.assert_array_equal(loaded.vertices, mesh.vertices)
            np.testing.assert_array_equal(loaded.visual.uv, mesh.visual.uv)
            np.testing.assert_array_equal(loaded.visual.material.baseColorFactor, mesh.visual.material.baseColorFactor)

    def test_disk_and_memory_candidates_produce_identical_assembly_spec(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            meshes = [trimesh.creation.box(), trimesh.creation.icosphere(subdivisions=1)]
            cameras = np.repeat(np.eye(4)[None], 2, axis=0)
            cameras[0, 0, 3] = -3
            cameras[1, 0, 3] = 3
            evidence = SimpleNamespace(extrinsics=cameras, source_ids=['a', 'b'])
            paths = [save_geometry(root/f'{i}.npz', mesh) for i, mesh in enumerate(meshes)]
            specs = []
            def worker(target, *, args, **kwargs):
                spec = Path(args[0])
                specs.append(json.loads(spec.read_text()))
                meshes[0].export(spec.parent/'assembled-cells.glb')
                return {}
            def scores(mesh, *args):
                return np.ones(len(mesh.faces)), np.ones(len(mesh.faces))
            with patch('genie3d_api.fusion_assembly.surface_scores', side_effect=scores), \
                 patch('genie3d_api.isolated_worker.run_isolated', side_effect=worker), \
                 patch('genie3d_api.fusion_patch_cells.Path.is_file', return_value=True), \
                 patch('genie3d_api.fusion_patch_cells.np.load', wraps=np.load):
                # A real quality archive avoids mocking data returned by np.load.
                np.savez(root/'photo-quality.npz', quality=np.ones((2, 2, 2)))
                assemble_cells(meshes, [0, 1], evidence, root)
                assemble_cells(DiskMeshes(paths), [0, 1], evidence, root)
            self.assertEqual(specs[0], specs[1])


if __name__ == '__main__':
    unittest.main()
