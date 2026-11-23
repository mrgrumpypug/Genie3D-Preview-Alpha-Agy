import ast
import copy
import io
import json
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from typing import Optional, List
from unittest.mock import patch

from fastapi import FastAPI, Form, File, UploadFile, HTTPException
from fastapi.testclient import TestClient
from PIL import Image
from genie3d_api.project_service import ProjectService
from genie3d_api.project_transfer import router as transfer_router
from genie3d_api.project_library import router as library_router


def cutter_document():
    return {'schema_version': 1, 'design': {'version': 1, 'name': 'Editable cutter',
        'points': [[100, 100], [900, 100], [900, 900], [100, 900]],
        'settings': {'size': 120, 'height': 16, 'wall': 1.4, 'edge': .6, 'rim': 4},
        'curvature': .8, 'cornerPoints': [0], 'details': {'mode': 'stamp', 'width': .8,
            'setback': 2, 'relief': 3, 'paths': [{'points': [[300, 400], [500, 300], [700, 400]], 'closed': False, 'corners': [1]}]}},
        'sourceName': 'reference.png', 'prompt': 'Saved prompt', 'editor': {'mode': 'alpha',
            'threshold': 129, 'tolerance': 4, 'detailThreshold': 161, 'minimumLength': 9,
            'editDetails': True, 'preview': False, 'raw': [[100, 100], [900, 100], [900, 900]]},
        'images': [{'role': role, 'path': f'cutter/{role}.png'} for role in ('original', 'image', 'drawing')]}


def project_app():
    """Use the real save/format route bodies without importing inference startup."""
    app = FastAPI()
    source = Path(__file__).resolve().parents[1] / 'genie3d_api/server.py'
    tree = ast.parse(source.read_text(encoding='utf-8'))
    routes = [node for node in tree.body if isinstance(node, ast.AsyncFunctionDef)
              and node.name in ('save_project_endpoint', 'project_format_endpoint')]
    namespace = dict(app=app, Optional=Optional, List=List, Form=Form, File=File,
        UploadFile=UploadFile, HTTPException=HTTPException, json=json,
        os=__import__('os'), uuid=__import__('uuid'), Path=Path, OUTPUT_DIR=tempfile.gettempdir())
    exec(compile(ast.Module(body=routes, type_ignores=[]), str(source), 'exec'), namespace)
    app.include_router(transfer_router)
    app.include_router(library_router)
    return app


class CutterProjectTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / 'cutter.genie3d'
        self.document = cutter_document()
        image = io.BytesIO()
        Image.new('RGBA', (12, 12), (90, 160, 200, 255)).save(image, 'PNG')
        self.png = image.getvalue()

    def tearDown(self):
        self.directory.cleanup()

    def save(self, document=None, images=None):
        return ProjectService.save_project(str(self.path), {'name': 'Cutter', 'revision': 7,
            'cookie_cutter': self.document if document is None else document},
            cutter_image_bytes_list=[self.png] * 3 if images is None else images)

    def test_real_container_roundtrip_preserves_editing_and_reference_bytes(self):
        result = self.save()
        self.assertEqual(result['manifest']['required_capabilities'], {'cookie_cutter': 1})
        loaded = ProjectService.load_project(str(self.path))
        self.assertEqual(loaded['project']['workspace'], 'cookie-cutter')
        self.assertEqual(loaded['project']['cookie_cutter'], self.document)
        self.assertEqual(loaded['project']['meshes'], [])
        with zipfile.ZipFile(self.path) as archive:
            for image in self.document['images']:
                self.assertEqual(archive.read(image['path']), self.png)

    def test_unfinished_and_crossing_design_can_be_saved_without_printable_geometry(self):
        for points in ([], [[100, 100], [900, 900], [900, 100], [100, 900]]):
            document = copy.deepcopy(self.document)
            document['design']['points'] = points
            document['design']['cornerPoints'] = []
            document['design']['settings']['size'] = None
            self.save(document)
            self.assertEqual(ProjectService.load_project(str(self.path))['project']['cookie_cutter'], document)

    def test_missing_asset_or_invalid_document_never_overwrites_previous_project(self):
        self.save()
        original = self.path.read_bytes()
        for change in ('images', 'version', 'coordinates', 'path'):
            document = copy.deepcopy(self.document)
            images = [self.png] * 3
            if change == 'images': images.pop()
            if change == 'version': document['schema_version'] = 999
            if change == 'coordinates': document['design']['points'][0][0] = float('inf')
            if change == 'path': document['images'][0]['path'] = '../outside.png'
            with self.assertRaises(RuntimeError): self.save(document, images)
            self.assertEqual(self.path.read_bytes(), original)

    def test_reader_rejects_missing_assets_and_missing_capability(self):
        self.save()
        with zipfile.ZipFile(self.path) as archive:
            entries = {name: archive.read(name) for name in archive.namelist()}
        for missing in ('asset', 'capability'):
            edited = dict(entries)
            if missing == 'asset': del edited['cutter/original.png']
            else:
                manifest = json.loads(edited['manifest.json'])
                del manifest['required_capabilities']
                edited['manifest.json'] = json.dumps(manifest)
            with zipfile.ZipFile(self.path, 'w') as archive:
                for name, data in edited.items(): archive.writestr(name, data)
            with self.assertRaises(ValueError): ProjectService.load_project(str(self.path))

    def test_real_multipart_save_import_library_and_both_thumbnail_paths(self):
        client = TestClient(project_app())
        runner = types.ModuleType('genie3d_api.gen_runner')
        with patch.dict(sys.modules, {'genie3d_api.gen_runner': runner}), patch('genie3d_api.project_library._sync_project_pictures_to_library'):
            self.assertEqual(client.get('/project/format').json()['capabilities']['cookie_cutter'], 1)
            response = client.post('/project/save', data={'destination_path': str(self.path), 'name': 'Cutter',
                'project_state_json': json.dumps({'cookie_cutter': self.document})},
                files=[('cutter_files', (f'{i}.png', self.png, 'image/png')) for i in range(3)])
            self.assertEqual(response.status_code, 200, response.text)
        imported = client.post('/project/import', files={'file': ('cutter.genie3d', self.path.read_bytes())})
        self.assertEqual(imported.status_code, 200, imported.text)
        data = imported.json()
        self.assertEqual(data['project']['cookie_cutter'], self.document)
        token = data['import_id']
        self.assertEqual(client.get(f'/project/import/{token}/asset', params={'entry': 'cutter/drawing.png'}).content, self.png)
        client.delete(f'/project/import/{token}')
        listing = client.post('/project/library/list', data={'folder': self.directory.name})
        self.assertEqual(listing.status_code, 200, listing.text)
        self.assertIn(str(self.path), [item['path'] for item in listing.json()['projects']])
        self.assertEqual(client.get('/project/library/thumbnail', params={'path': str(self.path)}).status_code, 200)
        document = copy.deepcopy(self.document)
        document['images'] = []
        self.save(document, [])
        thumbnail = client.get('/project/library/thumbnail', params={'path': str(self.path)})
        self.assertEqual(thumbnail.status_code, 200, thumbnail.text)
        self.assertEqual(Image.open(io.BytesIO(thumbnail.content)).size, (240, 180))


if __name__ == '__main__': unittest.main()
