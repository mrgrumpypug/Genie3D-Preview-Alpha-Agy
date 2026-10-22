"""Model-free review upload / integrity checks."""
import io
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch, Mock
from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image
from genie3d_api.batch_prepared import record_prepared, reviewed_subject
from genie3d_api.batch_routes import router, BatchSettings
from genie3d_api.batch_store import BatchStore


def png(size=(20, 20), mode='RGBA', color=(10, 20, 30, 150)):
    buffer = io.BytesIO()
    Image.new(mode, size, color).save(buffer, format='PNG')
    return buffer.getvalue()


class PreparedTests(unittest.TestCase):
    def test_worker_reuses_reviewed_cutout_and_preserves_original_without_segmentation(self):
        from genie3d_api.batch_worker import run_item
        class ReachedShape(Exception):
            pass
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); item_id = str(uuid.uuid4())
            folder = root / 'items' / item_id; folder.mkdir(parents=True)
            source = folder / 'source.upload'; source.write_bytes(png(mode='RGB', color=(100, 120, 140)))
            mask = folder / 'prepared.png'; mask.write_bytes(png())
            record_prepared(source, mask)
            segmentation = Mock(side_effect=AssertionError('must reuse reviewed subject'))
            def generate(mask_path, *_args, **_kwargs):
                with Image.open(mask_path) as selected:
                    self.assertEqual(selected.getpixel((0, 0)), (10, 20, 30, 150))
                with Image.open(Path(mask_path).parent / 'source.png') as original:
                    self.assertEqual(original.getpixel((0, 0)), (100, 120, 140, 255))
                raise ReachedShape()
            with patch.dict('sys.modules', {
                'genie3d_api.gen_runner': SimpleNamespace(release_generation_models=lambda: None, load_texture_pipeline=None, format_image_for_hunyuan=None),
                'genie3d_api.fusion_pipeline': SimpleNamespace(generate_hunyuan_prior_isolated=generate),
                'genie3d_api.segmentation': SimpleNamespace(remove_background=segmentation),
            }):
                with self.assertRaises(ReachedShape):
                    run_item(str(root), {'id': item_id, 'kind': 'image', 'attempt': 1, 'seed': 3, 'source': source.relative_to(root).as_posix()}, BatchSettings().model_dump())
            segmentation.assert_not_called()

    def test_receipt_rejects_changed_or_missing_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.upload'
            mask = source.parent / 'prepared.png'
            source.write_bytes(png())
            self.assertIsNone(reviewed_subject(source))
            mask.write_bytes(png())
            record_prepared(source, mask)
            self.assertEqual(reviewed_subject(source), mask)
            mask.write_bytes(png(color=(40, 50, 60, 150)))
            with self.assertRaisesRegex(ValueError, 'integrity'):
                reviewed_subject(source)
            mask.unlink()
            with self.assertRaisesRegex(ValueError, 'integrity'):
                reviewed_subject(source)

    def test_upload_keeps_original_and_rejects_invalid_subject_without_queueing(self):
        with tempfile.TemporaryDirectory() as directory:
            store = BatchStore(Path(directory) / 'Groups')
            group = store.create('Prepared', 'images', BatchSettings().model_dump(), 'tandem', 1, False)
            app = FastAPI(); app.include_router(router)
            client = TestClient(app)
            original = png(mode='RGB', color=(10, 20, 30))
            with patch('genie3d_api.batch_routes.get_manager', return_value=SimpleNamespace(store=store)):
                url = f"/batches/{group['id']}/images"
                result = client.post(url, files={'image': ('original.png', original), 'prepared': ('subject.png', png())})
                self.assertEqual(result.status_code, 200, result.text)
                item = store.page(group['id'])[0]
                source = store.folder(group['id']) / item['source']
                self.assertEqual(source.read_bytes(), original)
                self.assertEqual(reviewed_subject(source).read_bytes(), png())
                for invalid in (b'bad', png(size=(10, 10)), png(color=(0, 0, 0, 0))):
                    response = client.post(url, files={'image': ('original.png', original), 'prepared': ('subject.png', invalid)})
                    self.assertEqual(response.status_code, 422, response.text)
                self.assertEqual(store.summary(group['id'])['total'], 1)


if __name__ == '__main__':
    unittest.main()
