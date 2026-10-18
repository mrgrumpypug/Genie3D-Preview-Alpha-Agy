import io
import json
import unittest
import zipfile
import tempfile
import uuid
from unittest.mock import patch
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from genie3d_api.project_transfer import router, _sessions


class ProjectTransferTests(unittest.TestCase):
    def test_restored_photos_keep_image_content_types(self):
        from genie3d_api.project_transfer import read_asset
        entries = {'multi/a.JPG': 'image/jpeg', 'multi/b.jpeg': 'image/jpeg',
                   'multi/c.webp': 'image/webp', 'multi/d.png': 'image/png'}
        with patch.dict(_sessions, {'mime-fixture': {'entries': list(entries)}}):
            for entry, expected in entries.items():
                with self.subTest(entry=entry):
                    self.assertEqual(read_asset('mime-fixture', entry).media_type, expected)

    def setUp(self):
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)

    def archive(self, missing=False):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as archive:
            archive.writestr("manifest.json", json.dumps({"format": "Genie3D Project", "format_version": 2}))
            archive.writestr("project.json", json.dumps({"concepts": [], "meshes": [{"id": "mesh-a", "path": "meshes/a.glb"}]}))
            if not missing:
                archive.writestr("meshes/a.glb", b"glTF-original")
        return stream.getvalue()

    def test_upload_stream_asset_and_release(self):
        result = self.client.post('/project/import', files={'file': ('test.genie3d', self.archive())})
        self.assertEqual(result.status_code, 200, result.text)
        token = result.json()['import_id']
        temporary = Path(_sessions[token]['path'])
        self.assertEqual(result.json()['project']['active_mesh_id'], 'mesh-a')
        asset = self.client.get(f'/project/import/{token}/asset', params={'entry': 'meshes/a.glb'})
        self.assertEqual(asset.content, b'glTF-original')
        self.assertEqual(self.client.get(f'/project/import/{token}/asset', params={'entry': '../private'}).status_code, 404)
        self.assertEqual(self.client.delete(f'/project/import/{token}').status_code, 200)
        self.assertFalse(temporary.exists())
        self.assertEqual(self.client.get(f'/project/import/{token}/asset', params={'entry': 'meshes/a.glb'}).status_code, 404)

    def test_missing_asset_rejects_without_session(self):
        before = set(_sessions)
        result = self.client.post('/project/import', files={'file': ('broken.genie3d', self.archive(missing=True))})
        self.assertEqual(result.status_code, 422)
        self.assertEqual(set(_sessions), before)

    def test_reconstruction_restore_remaps_identity_and_rejects_missing_sources(self):
        original = str(uuid.uuid4())
        prefix = f'reconstructions/{original}/'
        state = {'schema_version': 1, 'reconstruction_id': original, 'sources': [
            {'id': str(i), 'image': f'source-{i}.png', 'mask': f'mask-{i}.png'} for i in range(2)]}
        def archive(missing=False):
            stream = io.BytesIO()
            files = {'state.json': json.dumps(state).encode(), **{
                f'{kind}-{i}.png': b'preserved pixels' for i in range(2) for kind in ('source', 'mask')}}
            if missing:
                del files['source-0.png']
            with zipfile.ZipFile(stream, 'w') as out:
                out.writestr('manifest.json', json.dumps({'format': 'Genie3D Project', 'format_version': 2}))
                out.writestr('project.json', json.dumps({'meshes': [{'id': 'mesh', 'path': 'meshes/a.glb',
                    'generation': {'reconstruction_id': original}}], 'reconstruction': {'schema_version': 1,
                    'entries': [{'id': original, 'assets': [prefix+name for name in files]}]}}))
                out.writestr('meshes/a.glb', b'glTF-original')
                for name, content in files.items():
                    out.writestr(prefix+name, content)
            return stream.getvalue()
        with tempfile.TemporaryDirectory() as directory, patch('genie3d_api.gen_runner.OUTPUT_DIR', directory), \
             patch('genie3d_api.project_library.extract_pictures_from_archive'):
            response = self.client.post('/project/import', files={'file': ('new.genie3d', archive())})
            self.assertEqual(response.status_code, 200, response.text)
            restored = response.json()['project']['meshes'][0]['generation']['reconstruction_id']
            self.assertNotEqual(restored, original)
            folder = Path(directory)/f'{restored}.reconstruction'
            self.assertEqual(json.loads((folder/'state.json').read_text())['reconstruction_id'], restored)
            self.assertEqual((folder/'source-0.png').read_bytes(), b'preserved pixels')
            self.client.delete('/project/import/'+response.json()['import_id'])
            before = set(Path(directory).iterdir())
            response = self.client.post('/project/import', files={'file': ('bad.genie3d', archive(True))})
            self.assertEqual(response.status_code, 422)
            self.assertEqual(set(Path(directory).iterdir()), before)


if __name__ == '__main__':
    unittest.main()
