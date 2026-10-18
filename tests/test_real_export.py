import ast
import asyncio
import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class RealExportTests(unittest.TestCase):
    def test_current_mesh_upload_writes_readable_files(self):
        import trimesh
        from typing import Optional
        from fastapi import FastAPI, File, Form, UploadFile, HTTPException
        from fastapi.testclient import TestClient
        app = FastAPI()
        tree = ast.parse((ROOT / 'genie3d_api/server.py').read_text(encoding='utf-8'))
        endpoint = next(node for node in tree.body if isinstance(node, ast.AsyncFunctionDef) and node.name == 'export_uploaded_mesh')
        namespace = dict(app=app, File=File, Form=Form, UploadFile=UploadFile,
                         HTTPException=HTTPException, Optional=Optional, os=os, asyncio=asyncio)
        exec(compile(ast.Module(body=[endpoint], type_ignores=[]), 'server.py', 'exec'), namespace)
        client = TestClient(app)
        mesh = trimesh.creation.box(extents=[1, 2, 3])
        glb = mesh.export(file_type='glb')
        with TemporaryDirectory() as directory:
            for fmt in ('stl', 'glb', 'obj', 'ply', '3mf'):
                with self.subTest(format=fmt):
                    target = Path(directory) / f'actual edited mesh.{fmt}'
                    response = client.post('/export/upload', files={'mesh': ('current.glb', glb)},
                        data={'format': fmt, 'units': 'm', 'destination_path': str(target)})
                    self.assertEqual(response.status_code, 200, response.text)
                    result = response.json()
                    self.assertEqual(result['status'], 'completed')
                    self.assertEqual(result['size_bytes'], target.stat().st_size)
                    if fmt == '3mf':
                        import zipfile
                        import xml.etree.ElementTree as ET
                        with zipfile.ZipFile(target) as package:
                            model = ET.fromstring(package.read('3D/3dmodel.model'))
                            self.assertEqual(model.attrib['unit'], 'meter')
                            self.assertEqual(len(model.findall('.//{*}triangle')), 12)
                            self.assertEqual(len(model.findall('.//{*}vertex')), 8)
                            self.assertIn('_rels/.rels', package.namelist())
                    else:
                        loaded = trimesh.load(target, force='mesh')
                        self.assertEqual(len(loaded.faces), 12)
                        self.assertTrue(all(abs(a - b) < 0.0001 for a, b in zip(loaded.extents, [1, 2, 3])))
            invalid = client.post('/export/upload', files={'mesh': ('current.glb', b'invalid')},
                data={'destination_path': str(Path(directory) / 'failed.stl')})
            self.assertEqual(invalid.status_code, 422)
            self.assertFalse((Path(directory) / 'failed.stl').exists())

    def test_failed_conversion_preserves_previous_export(self):
        from genie3d_api.export_service import ExportService
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'bad.glb'
            target = Path(directory) / 'saved.stl'
            source.write_bytes(b'bad mesh')
            target.write_bytes(b'existing export')
            with self.assertRaises(Exception):
                ExportService.export_geometry(str(source), 'stl', str(target))
            self.assertEqual(target.read_bytes(), b'existing export')

    def test_auto_level_grounds_base_at_zero(self):
        from genie3d_api.export_service import ExportService
        import trimesh
        mesh = trimesh.creation.box(extents=[1, 1, 2])
        rot = trimesh.transformations.rotation_matrix(0.4, [1, 0, 0])
        mesh.apply_transform(rot)
        mesh.apply_translation([10, 20, 30])
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'tilted.glb'
            target = Path(directory) / 'leveled.stl'
            mesh.export(source)
            res = ExportService.export_geometry(
                input_mesh_path=str(source),
                output_format='stl',
                destination_path=str(target),
                units='mm',
                auto_level=True,
            )
            self.assertEqual(res['status'], 'completed')
            loaded = trimesh.load(target, force='mesh')
            self.assertAlmostEqual(loaded.bounds[0, 2], 0.0, places=3)

    def test_auto_level_preserves_authored_upright_pose_with_sloped_base(self):
        from genie3d_api.export_service import auto_level_to_bed
        import numpy as np
        import trimesh

        # Y-up glTF prism whose authored vertical edges are upright even though
        # its broad bottom face is sloped. A support-facet heuristic tips this.
        slope = np.tan(np.radians(7.0))
        vertices = np.array([
            [-1, -slope, -0.5], [1, slope, -0.5], [1, slope, 0.5], [-1, -slope, 0.5],
            [-1, 2 - slope, -0.5], [1, 2 + slope, -0.5], [1, 2 + slope, 0.5], [-1, 2 - slope, 0.5],
        ])
        faces = np.array([
            [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7],
            [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
            [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7],
        ])
        mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)

        auto_level_to_bed(mesh, source_y_up=True)

        authored_vertical = mesh.vertices[4] - mesh.vertices[0]
        authored_vertical /= np.linalg.norm(authored_vertical)
        np.testing.assert_allclose(authored_vertical, [0, 0, 1], atol=1e-7)
        self.assertAlmostEqual(mesh.bounds[0, 2], 0.0, places=7)


if __name__ == '__main__':
    unittest.main()
