"""Exercise the real selection endpoint with model work stubbed out."""
import ast
import asyncio
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class SelectionReleaseTests(unittest.TestCase):
    def endpoint(self, name='segment_sam2'):
        from fastapi import FastAPI, File, Form, UploadFile
        from fastapi.responses import JSONResponse
        from fastapi.testclient import TestClient
        app = FastAPI()
        tree = ast.parse((ROOT / 'genie3d_api/server.py').read_text(encoding='utf-8'))
        function = next(node for node in tree.body if isinstance(node, ast.AsyncFunctionDef) and node.name == name)
        namespace = dict(app=app, File=File, Form=Form, UploadFile=UploadFile,
                         JSONResponse=JSONResponse, asyncio=asyncio, json=json, sys=sys)
        exec(compile(ast.Module(body=[function], type_ignores=[]), 'server.py', 'exec'), namespace)
        return TestClient(app, raise_server_exceptions=False)

    def test_completed_selection_releases_models_before_returning(self):
        from genie3d_api import segmentation
        events = []
        def select(*args, **kwargs):
            events.append('select')
            return b'cutout', {}
        with patch.object(segmentation, 'remove_background', side_effect=select), \
             patch.object(segmentation, 'purge_all_segmentation_vram', side_effect=lambda **kwargs: events.append(('release', kwargs))), \
             patch.object(segmentation.interactive_session_manager, 'set_image') as precache:
            response = self.endpoint().post('/segment_sam2', files={'image': ('test.png', b'input')},
                                            data={'precache_interactive': 'false'})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(events, ['select', ('release', {'force_all': True})])
            precache.assert_not_called()

    def test_selection_and_fallback_failure_still_release_models(self):
        from genie3d_api import segmentation
        with patch.object(segmentation, 'remove_background', side_effect=RuntimeError('test selection failure')), \
             patch.object(segmentation, 'purge_all_segmentation_vram') as release, \
             patch('sys.stderr', new_callable=io.StringIO):
            response = self.endpoint().post('/segment_sam2', files={'image': ('test.png', b'input')},
                                            data={'precache_interactive': 'false'})
            self.assertEqual(response.status_code, 500)
            release.assert_called_once_with(force_all=True)

    def test_single_image_tiers_release_their_models(self):
        from genie3d_api import segmentation
        from PIL import Image
        image = io.BytesIO()
        Image.new('RGB', (32, 32), 'white').save(image, format='PNG')
        for function, worker, route in (
            ('segment_tier1_proposal', 'run_tier1_proposal', '/segment/tier1_proposal'),
            ('segment_tier2_cropped', 'run_tier2_and_3', '/segment/tier2_cropped'),
        ):
            for failure in (False, True):
                with self.subTest(function=function, failure=failure), \
                     patch.object(segmentation, worker, return_value={}, side_effect=RuntimeError('test failure') if failure else None), \
                     patch.object(segmentation, 'unload_active_engine') as unload:
                    response = self.endpoint(function).post(route, files={'image': ('test.png', image.getvalue())})
                    self.assertEqual(response.status_code, 500 if failure else 200, response.text)
                    unload.assert_called_once()


if __name__ == '__main__':
    unittest.main()
