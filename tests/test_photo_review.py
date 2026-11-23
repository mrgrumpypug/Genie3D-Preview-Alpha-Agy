"""Photo review container persistence without inference or a running application."""
import asyncio
import ast
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from genie3d_api.project_service import ProjectService


class PhotoReviewTests(unittest.TestCase):
    def save(self, path, selections=None, items=None):
        return ProjectService.save_project(str(path), {
            'name': 'Review', 'photo_review': {'schema_version': 1, 'items': items or [
                {'id': 'a', 'source_index': 0, 'manual': True},
                {'id': 'b', 'source_index': 1, 'manual': False}]}},
            multi_image_bytes_list=[b'original-a', b'original-b'],
            multi_image_filenames=['same.png', 'same.png'],
            multi_selection_bytes_list=selections if selections is not None else [b'manual-a', b'auto-b'])

    def test_duplicate_filenames_keep_distinct_originals_and_review_assets(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'review.genie3d'
            self.save(path)
            result = ProjectService.load_project(str(path))
            document = result['project']
            self.assertEqual(document['photo_review']['schema_version'], 1)
            self.assertEqual([entry['id'] for entry in document['photo_review']['items']], ['a', 'b'])
            with zipfile.ZipFile(path) as archive:
                self.assertEqual(len(archive.namelist()), len(set(archive.namelist())))
                self.assertEqual([archive.read(entry['path']) for entry in document['multi_sources']], [b'original-a', b'original-b'])
                self.assertEqual([archive.read(entry['selected_path']) for entry in document['photo_review']['items']], [b'manual-a', b'auto-b'])

    def test_invalid_or_missing_selection_never_overwrites_previous_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'review.genie3d'
            self.save(path)
            previous = path.read_bytes()
            for selections in ([b''], [b'', b'auto-b']):
                with self.assertRaises(RuntimeError):
                    self.save(path, selections=selections)
                self.assertEqual(path.read_bytes(), previous)
            with self.assertRaises(RuntimeError):
                self.save(path, items=[{'id': 'a', 'source_index': 0}, {'id': 'a', 'source_index': 1}])
            self.assertEqual(path.read_bytes(), previous)

    def test_missing_cutout_or_unknown_review_version_rejected_on_load(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'review.genie3d'
            self.save(path)
            with zipfile.ZipFile(path) as archive:
                entries = {name: archive.read(name) for name in archive.namelist()}
            for version, missing in [(1, True), (8, False)]:
                document = json.loads(entries['project.json'])
                document['photo_review']['schema_version'] = version
                bad = Path(folder) / f'bad-{version}.genie3d'
                with zipfile.ZipFile(bad, 'w') as archive:
                    for name, data in entries.items():
                        if missing and name == 'multi/selections/01.png':
                            continue
                        archive.writestr(name, json.dumps(document) if name == 'project.json' else data)
                with self.assertRaises(ValueError):
                    ProjectService.load_project(str(bad))

    def test_legacy_projects_still_open_and_capability_is_advertised(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'old.genie3d'
            ProjectService.save_project(str(path), {'name': 'Old'})
            self.assertNotIn('photo_review', ProjectService.load_project(str(path))['project'])
        source = ast.parse((Path(__file__).parents[1] / 'genie3d_api/server.py').read_text(encoding='utf-8'))
        endpoint = next(node for node in source.body if isinstance(node, ast.AsyncFunctionDef) and node.name == 'project_format_endpoint')
        endpoint.decorator_list = []
        namespace = {}
        exec(compile(ast.Module(body=[endpoint], type_ignores=[]), '<format>', 'exec'), namespace)
        response = asyncio.run(namespace['project_format_endpoint']())
        self.assertEqual(response['format_version'], 2)
        self.assertEqual(response['capabilities']['photo_review'], 1)


if __name__ == '__main__':
    unittest.main()
