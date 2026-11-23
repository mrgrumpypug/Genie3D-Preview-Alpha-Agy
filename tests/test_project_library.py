import json
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from genie3d_api.project_library import router


class ProjectLibraryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        app = FastAPI()
        app.include_router(router)
        self.client = TestClient(app)

    def tearDown(self):
        self.directory.cleanup()

    def project(self, name):
        path = self.root / (name + '.genie3d')
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('manifest.json', json.dumps({'format': 'Genie3D Project'}))
            archive.writestr('project.json', json.dumps({'name': name}))
            archive.writestr('meshes/original.glb', b'geometry-must-survive')
        return path

    def test_list_prunes_missing_invalid_and_duplicate_entries(self):
        real = self.project('Real')
        (self.root / 'fake.genie3d').write_text('placeholder')
        response = self.client.post('/project/library/list', data={
            'folder': str(self.root), 'known_paths': json.dumps([str(real), str(self.root / 'gone.genie3d')])})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([p['name'] for p in response.json()['projects']], ['Real'])

    def test_rename_preserves_assets_then_delete_is_recoverable(self):
        original = self.project('First')
        renamed = self.client.post('/project/library/rename', data={'path': str(original), 'name': 'My sculpture'})
        self.assertEqual(renamed.status_code, 200, renamed.text)
        destination = Path(renamed.json()['path'])
        self.assertFalse(original.exists())
        with zipfile.ZipFile(destination) as archive:
            self.assertEqual(json.loads(archive.read('project.json'))['name'], 'My sculpture')
            self.assertEqual(archive.read('meshes/original.glb'), b'geometry-must-survive')
        self.assertEqual(self.client.get('/project/library/file', params={'path': str(destination)}).status_code, 200)
        deleted = self.client.post('/project/library/delete', data={'path': str(destination)})
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(destination.exists())
        self.assertTrue(Path(deleted.json()['trash_path']).is_file())
        self.assertEqual(self.client.post('/project/library/list', data={'folder': str(self.root)}).json()['projects'], [])

    def test_collision_traversal_reserved_and_nonproject_deletion_preserve_files(self):
        source = self.project('Keep')
        target = self.project('Existing')
        before = source.read_bytes(), target.read_bytes()
        for name in ('Existing', '../escaped', 'CON', 'bad/name', 'bad.', ''):
            response = self.client.post('/project/library/rename', data={'path': str(source), 'name': name})
            self.assertIn(response.status_code, (409, 422))
            self.assertEqual((source.read_bytes(), target.read_bytes()), before)
        other = self.root / 'notes.txt'
        other.write_text('keep')
        self.assertEqual(self.client.post('/project/library/delete', data={'path': str(other)}).status_code, 409)
        self.assertEqual(other.read_text(), 'keep')

    def test_subject_thumbnail_preserves_color_and_uses_mask_alpha(self):
        from PIL import Image, ImageDraw
        path = self.project('Subject')
        color = Image.new('RGB', (100, 100), (230, 90, 20))
        mask = Image.new('RGBA', (100, 100), (0, 0, 0, 0))
        ImageDraw.Draw(mask).ellipse((20, 10, 80, 90), fill=(255, 255, 255, 255))
        def png(image):
            out = io.BytesIO()
            image.save(out, 'PNG')
            return out.getvalue()
        # Rebuild a small synthetic container, not a user project.
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('manifest.json', json.dumps({'format': 'Genie3D Project'}))
            archive.writestr('project.json', json.dumps({'active_concept_id': 'a', 'concepts': [
                {'id': 'a', 'path': 'color.png', 'mask_path': 'mask.png'}]}))
            archive.writestr('color.png', png(color))
            archive.writestr('mask.png', png(mask))
        response = self.client.get('/project/library/thumbnail', params={'path': str(path)})
        self.assertEqual(response.status_code, 200, response.text if response.status_code != 200 else '')
        image = Image.open(io.BytesIO(response.content))
        self.assertEqual(image.size, (61, 81))
        self.assertEqual(image.getpixel((30, 40)), (230, 90, 20, 255))
        self.assertEqual(image.getpixel((0, 0))[3], 0)

    def test_legacy_image_thumbnail_and_missing_preview(self):
        from PIL import Image
        path = self.project('Legacy')
        image = io.BytesIO()
        Image.new('RGB', (600, 200), 'blue').save(image, 'PNG')
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('manifest.json', json.dumps({'format': 'Genie3D Project'}))
            archive.writestr('project.json', json.dumps({'source': {'original': 'source.png'}}))
            archive.writestr('source.png', image.getvalue())
        result = self.client.get('/project/library/thumbnail', params={'path': str(path)})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(Image.open(io.BytesIO(result.content)).size, (240, 80))
        empty = self.project('No image')
        self.assertEqual(self.client.get('/project/library/thumbnail', params={'path': str(empty)}).status_code, 404)

    def test_trash_lifecycle_and_autosave(self):
        proj = self.project('TrashMe')
        # Initially trash is empty
        t_res = self.client.post('/project/library/trash/list', data={'folder': str(self.root)})
        self.assertEqual(t_res.status_code, 200)
        self.assertEqual(t_res.json()['count'], 0)

        # Delete project
        del_res = self.client.post('/project/library/delete', data={'path': str(proj)})
        self.assertEqual(del_res.status_code, 200)
        trash_path = del_res.json()['trash_path']

        # Trash now has 1 item
        t_res2 = self.client.post('/project/library/trash/list', data={'folder': str(self.root)})
        self.assertEqual(t_res2.status_code, 200)
        self.assertEqual(t_res2.json()['count'], 1)
        self.assertEqual(t_res2.json()['items'][0]['path'], trash_path)

        # Restore project
        rest_res = self.client.post('/project/library/trash/restore', data={'path': trash_path})
        self.assertEqual(rest_res.status_code, 200)
        restored_path = Path(rest_res.json()['path'])
        self.assertTrue(restored_path.is_file())

        # Trash count is now 0 again
        t_res3 = self.client.post('/project/library/trash/list', data={'folder': str(self.root)})
        self.assertEqual(t_res3.json()['count'], 0)

        # Test autosave check & discard
        autosave_dir = self.root / '.autosave'
        autosave_dir.mkdir(exist_ok=True)
        autosave_file = autosave_dir / 'autosave.genie3d'
        with zipfile.ZipFile(autosave_file, 'w') as archive:
            archive.writestr('manifest.json', json.dumps({'format': 'Genie3D Project'}))
            archive.writestr('project.json', json.dumps({'name': 'Recovered Project'}))
        
        as_res = self.client.get('/project/library/autosave/check', params={'folder': str(self.root)})
        self.assertEqual(as_res.status_code, 200)
        self.assertTrue(as_res.json()['hasAutosave'])
        self.assertEqual(as_res.json()['name'], 'Recovered Project')

        # Discard autosave
        disc_res = self.client.post('/project/library/autosave/discard', data={'folder': str(self.root)})
        self.assertEqual(disc_res.status_code, 200)
        as_res2 = self.client.get('/project/library/autosave/check', params={'folder': str(self.root)})
        self.assertFalse(as_res2.json()['hasAutosave'])

    def test_multi_sources_save_and_load(self):
        from genie3d_api.project_service import ProjectService
        target = self.root / "MultiTest.genie3d"
        state = {
            "name": "MultiTest",
            "meshes": [{"id": "mesh_01", "path": "meshes/mesh_01/model.glb", "generation": {"input_count": 2}}],
            "active_mesh_id": "mesh_01",
        }
        res = ProjectService.save_project(
            destination_path=str(target),
            project_state=state,
            mesh_glb_bytes=b"glb-data",
            multi_image_bytes_list=[b"image1", b"image2"],
            multi_image_filenames=["photo1.png", "photo2.png"],
        )
        self.assertEqual(res["status"], "ok")
        self.assertTrue(target.is_file())
        with zipfile.ZipFile(target) as arc:
            namelist = arc.namelist()
            self.assertIn("multi/01/photo1.png", namelist)
            self.assertIn("multi/02/photo2.png", namelist)
            self.assertEqual(arc.read("multi/01/photo1.png"), b"image1")
            self.assertEqual(arc.read("multi/02/photo2.png"), b"image2")
            doc = json.loads(arc.read("project.json"))
            self.assertEqual(len(doc.get("multi_sources", [])), 2)
            self.assertEqual(doc["multi_sources"][0]["name"], "photo1.png")
        loaded = ProjectService.load_project(str(target))
        self.assertEqual(len(loaded["project"]["multi_sources"]), 2)

    def test_media_library_deduplication(self):
        """Test that extracting pictures from projects doesn't create duplicates."""
        from genie3d_api.project_library import extract_pictures_from_archive, _MEDIA_DIR
        import tempfile
        import shutil
        
        # Create a temporary media library for this test
        temp_media_dir = self.root / "media_library"
        temp_media_dir.mkdir(exist_ok=True)
        
        # Temporarily override _MEDIA_DIR
        original_media_dir = temp_media_dir
        
        # Create a source image
        source_image = b"test_image_content_12345"
        
        # Create first project with the image
        project1 = self.root / "Project1.genie3d"
        with zipfile.ZipFile(project1, 'w') as archive:
            archive.writestr('manifest.json', json.dumps({'format': 'Genie3D Project'}))
            archive.writestr('project.json', json.dumps({'name': 'Project1'}))
            archive.writestr('source/original.png', source_image)
        
        # Extract from first project
        # We need to temporarily patch _MEDIA_DIR
        import genie3d_api.project_library as lib_module
        old_media_dir = lib_module._MEDIA_DIR
        lib_module._MEDIA_DIR = temp_media_dir
        
        try:
            extract_pictures_from_archive(project1)
            
            # Check that the file was created
            files = [p for p in temp_media_dir.iterdir() if p.suffix in (".png", ".jpg")]
            self.assertEqual(len(files), 1)
            first_file = files[0]
            self.assertTrue(first_file.name.startswith("Project1"))
            self.assertEqual(first_file.read_bytes(), source_image)
            
            # Create second project with the SAME image
            project2 = self.root / "Project2.genie3d"
            with zipfile.ZipFile(project2, 'w') as archive:
                archive.writestr('manifest.json', json.dumps({'format': 'Genie3D Project'}))
                archive.writestr('project.json', json.dumps({'name': 'Project2'}))
                archive.writestr('source/original.png', source_image)
            
            # Extract from second project
            extract_pictures_from_archive(project2)
            
            # Check that NO duplicate was created
            files = [p for p in temp_media_dir.iterdir() if p.suffix in (".png", ".jpg")]
            self.assertEqual(len(files), 1, "Expected only 1 file, but found duplicates")
            
            # The original file should still exist with the same content
            self.assertEqual(files[0].read_bytes(), source_image)
            
        finally:
            # Restore original _MEDIA_DIR
            lib_module._MEDIA_DIR = old_media_dir

    def test_media_original_metadata_shared_references_and_legacy_duplicates(self):
        from unittest.mock import patch
        import genie3d_api.project_library as lib
        media = self.root / 'metadata_media'
        media.mkdir()
        (media / 'old.jpg').write_bytes(b'original-photo')
        (media / 'copy.png').write_bytes(b'original-photo')
        (media / 'old_cutout.png').write_bytes(b'masked-photo')
        (media / 'reconstruction_preview.png').write_bytes(b'reconstruction-preview')
        with patch.object(lib, '_MEDIA_DIR', media), patch.object(lib, '_sync_project_pictures_to_library'):
            for name in ('First', 'Second'):
                project = self.root / f'{name}.genie3d'
                with zipfile.ZipFile(project, 'w') as archive:
                    archive.writestr('project.json', json.dumps({
                        'source': {'original': 'source/original.png', 'mask': 'source/mask.png'},
                        'multi_sources': [{'path': 'multi/photo.jpg'}, {'path': 'multi/first.jpg'}, {'path': 'multi/cutout.png', 'role': 'masked'}],
                    }))
                    archive.writestr('source/original.png', b'reconstruction-preview')
                    archive.writestr('source/mask.png', b'mask-data')
                    archive.writestr('multi/photo.jpg', b'second-photo')
                    archive.writestr('multi/first.jpg', b'original-photo')
                    archive.writestr('multi/cutout.png', b'masked-photo')
                    archive.writestr('multi/unreferenced.png', b'other-derivative')
                lib.extract_pictures_from_archive(project)
            result = self.client.get('/project/library/media/list').json()
            self.assertEqual(result['count'], 2)
            self.assertEqual(len(set(item['id'] for item in result['items'])), 2)
            index = lib._read_media_index()
            identity = lib._get_file_hash(b'original-photo')
            self.assertEqual(len(index['assets'][identity]['references']), 2)
            self.assertTrue((media / 'old_cutout.png').exists(), 'Legacy derivatives must remain preserved')
            self.assertTrue((media / 'reconstruction_preview.png').exists())
            self.assertEqual(sum(p.read_bytes() == b'second-photo' for p in media.iterdir()), 1)

    def test_media_upload_deduplicates_and_preserves_same_name_different_images(self):
        from unittest.mock import patch
        import genie3d_api.project_library as lib
        media = self.root / 'uploads'
        with patch.object(lib, '_MEDIA_DIR', media), patch.object(lib, '_sync_project_pictures_to_library'):
            def upload(name, content):
                response = self.client.post('/project/library/media/save', files={'file': (name, content, 'image/png')})
                self.assertEqual(response.status_code, 200, response.text)
                return response.json()['item']
            first = upload('photo.png', b'first')
            duplicate = upload('renamed.jpg', b'first')
            second = upload('photo.png', b'second')
            self.assertEqual(first['id'], duplicate['id'])
            self.assertNotEqual(first['id'], second['id'])
            self.assertNotEqual(first['name'], second['name'])
            self.assertEqual((media / first['name']).read_bytes(), b'first')
            self.assertEqual((media / second['name']).read_bytes(), b'second')
            self.assertEqual(self.client.get('/project/library/media/list').json()['count'], 2)
            # Identities persist when the index is reloaded, including embedded metadata differences.
            from PIL import Image, PngImagePlugin
            image = Image.new('RGB', (4, 4), 'red')
            a, b = io.BytesIO(), io.BytesIO()
            image.save(a, format='PNG')
            metadata = PngImagePlugin.PngInfo()
            metadata.add_text('description', 'different metadata')
            image.save(b, format='PNG', pnginfo=metadata)
            self.assertEqual(upload('red.png', a.getvalue())['id'], upload('red-copy.png', b.getvalue())['id'])
            self.client.post('/project/library/media/delete', data={'name': first['name']})
            self.assertNotIn(first['id'], [item['id'] for item in self.client.get('/project/library/media/list').json()['items']])

    def test_media_file_cors_and_cache_headers(self):
        import genie3d_api.project_library as lib_module
        temp_media = self.root / "media_test"
        temp_media.mkdir(exist_ok=True)
        sample = temp_media / "sample.jpg"
        sample.write_bytes(b"sample-jpeg-bytes")
        old_dir = lib_module._MEDIA_DIR
        lib_module._MEDIA_DIR = temp_media
        try:
            # Without origin header (e.g. no-cors img tag)
            res_no_origin = self.client.get('/project/library/media/file', params={'name': 'sample.jpg'})
            self.assertEqual(res_no_origin.status_code, 200)
            self.assertEqual(res_no_origin.headers.get('access-control-allow-origin'), '*')
            self.assertIn('Origin', res_no_origin.headers.get('vary', ''))
            self.assertIn('no-cache', res_no_origin.headers.get('cache-control', ''))

            # With origin header (e.g. cors fetch)
            res_origin = self.client.get('/project/library/media/file', params={'name': 'sample.jpg'}, headers={'Origin': 'http://tauri.localhost'})
            self.assertEqual(res_origin.status_code, 200)
            self.assertIn(res_origin.headers.get('access-control-allow-origin'), ('*', 'http://tauri.localhost'))
        finally:
            lib_module._MEDIA_DIR = old_dir


if __name__ == '__main__':
    unittest.main()


