"""Sheet layout, provenance and repeatable upload contracts (no model inference)."""
import io
import json
import tempfile
import unittest
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from PIL import Image
from fastapi import FastAPI
from fastapi.testclient import TestClient
from genie3d_api.batch_routes import router, BatchSettings
from genie3d_api.batch_sheets import regions_from_mask, open_sheet, detect_sheet, validate_bounds, VERSION
from genie3d_api.batch_store import BatchStore
from genie3d_api.hardware_arbiter import arbiter


def png(size=(200,100), alpha=255):
    output = io.BytesIO()
    Image.new('RGBA', size, (130,140,150,alpha)).save(output, 'PNG')
    return output.getvalue()


class SheetLayoutTests(unittest.TestCase):
    def test_cancelled_disk_request_waits_for_its_worker(self):
        import asyncio
        import threading
        from genie3d_api.batch_sheet_intake import owned_io
        entered = threading.Event(); finish = threading.Event(); completed = threading.Event()
        def work():
            entered.set(); finish.wait(5); completed.set()
        async def run():
            task = asyncio.create_task(owned_io(work))
            while not entered.is_set(): await asyncio.sleep(.001)
            task.cancel(); await asyncio.sleep(.01)
            self.assertFalse(task.done())
            finish.set()
            with self.assertRaises(asyncio.CancelledError): await task
            self.assertTrue(completed.is_set())
        asyncio.run(run())

    def test_grid_reading_order_and_small_caption_rejection(self):
        mask = np.zeros((600,900), dtype='uint8')
        for y in (50,330):
            for x in (50,350,650):
                mask[y:y+180,x:x+130] = 255
                mask[y+185:y+190,x:x+130] = 255
        boxes = regions_from_mask(mask, (1800,1200))
        self.assertEqual(len(boxes), 6)
        self.assertTrue(boxes[0][0] < boxes[1][0] < boxes[2][0])
        self.assertTrue(boxes[3][1] > boxes[2][1])
        self.assertGreaterEqual(boxes[0][2], 360)

    def test_close_body_parts_and_nearby_subjects(self):
        mask = np.zeros((400,600), dtype='uint8')
        for x in (50,310):
            mask[20:100,x:x+100] = 255
            mask[102:320,x:x+100] = 255
        boxes = regions_from_mask(mask, (600,400))
        self.assertEqual(len(boxes), 2)
        self.assertLessEqual(boxes[0][2], boxes[1][0])

    def test_empty_transparent_and_single_subject(self):
        empty = detect_sheet(png(alpha=0), neural=False)
        self.assertEqual(empty['regions'], [])
        self.assertTrue(empty['warnings'])
        image = Image.new('RGBA', (200,200), (0,0,0,0))
        image.paste((130,130,130,255), (40,20,160,180))
        output = io.BytesIO(); image.save(output, 'PNG')
        self.assertEqual(len(detect_sheet(output.getvalue(), neural=False)['regions']), 1)

    def test_exif_orientation_and_validation(self):
        image = Image.new('RGB', (40,20), 'white'); exif = image.getexif(); exif[274] = 6
        output = io.BytesIO(); image.save(output, 'JPEG', exif=exif)
        with open_sheet(output.getvalue()) as decoded:
            self.assertEqual(decoded.size, (20,40))
        self.assertEqual(detect_sheet(output.getvalue(), neural=False)['orientation'],6)
        for bounds in ([0,0,0,10], [-1,0,10,10], [0,0,201,10], [0,0,1.5,10]):
            with self.assertRaises(ValueError): validate_bounds(bounds, (200,100))
        with patch('genie3d_api.batch_sheets.MAX_BYTES', 10):
            with self.assertRaises(ValueError): open_sheet(png())
        with patch('genie3d_api.batch_sheets.MAX_PIXELS', 10):
            with self.assertRaises(ValueError): open_sheet(png())

    def test_detector_reservation_releases_on_failure(self):
        app = FastAPI(); app.include_router(router)
        with TestClient(app) as client:
            arbiter.acquire_exclusive('sheet-test-existing')
            try:
                response = client.post('/batches/detect-sheet', files={'image': ('sheet.png', png())})
                self.assertEqual(response.status_code,409)
            finally: arbiter.release('sheet-test-existing')
            with patch('genie3d_api.batch_sheets.detect_sheet', side_effect=ValueError('bad image')):
                self.assertEqual(client.post('/batches/detect-sheet', files={'image': ('sheet.png',png())}).status_code,422)
            self.assertFalse(arbiter.locked())


class SheetIntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = BatchStore(Path(self.temp.name) / 'Groups')
        self.group = self.store.create('Sheet', 'images', BatchSettings().model_dump(), 'tandem',1,False)['id']
        app = FastAPI(); app.include_router(router); self.client = TestClient(app)
        self.manager = patch('genie3d_api.batch_routes.get_manager', return_value=SimpleNamespace(store=self.store))
        self.manager.start()
    def tearDown(self):
        self.manager.stop(); self.client.close(); self.temp.cleanup()
    def upload(self, item, sheet_id, bounds='[0,0,100,100]', source=None):
        return self.client.post(f'/batches/{self.group}/images',
            data={'upload_id':item, 'sheet_id':sheet_id, 'bounds':bounds, 'extraction_version':VERSION},
            files={'image':('crop.png', source or png((100,100))), 'prepared':('subject.png',png((100,100),150))})
    def sheet(self):
        response = self.client.post(f'/batches/{self.group}/sheets', files={'image':('sheet.png',png())})
        self.assertEqual(response.status_code,200,response.text)
        return response.json()['id']
    def test_sheet_saved_once_and_replayed_child_is_not_duplicated(self):
        sheet_id = self.sheet(); self.assertEqual(self.sheet(),sheet_id)
        self.assertEqual(len(list((self.store.folder(self.group)/'sheets').glob('*.source'))),1)
        item = str(uuid.uuid4())
        for _ in range(2):
            response = self.upload(item,sheet_id); self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(self.store.summary(self.group)['total'],1)
        root = self.store.folder(self.group)
        provenance = json.loads((root/'items'/item/'sheet.json').read_text())
        self.assertEqual(provenance['source_sha256'],sheet_id)
        self.assertEqual(provenance['bounds'],[0,0,100,100])
        self.assertEqual((root/provenance['source']).read_bytes(),png())
        response = self.upload(item,sheet_id, source=png((100,100),230))
        self.assertEqual(response.status_code,422)
        self.assertEqual(self.store.summary(self.group)['total'],1)
    def test_reject_bad_bounds_empty_masks_and_missing_original(self):
        sheet_id = self.sheet()
        for bounds in ('[0,0,201,100]', '[0,0,50,100]', '[0,0,0,0]', 'not-json'):
            self.assertEqual(self.upload(str(uuid.uuid4()),sheet_id,bounds).status_code,422)
        (self.store.folder(self.group)/'sheets'/(sheet_id+'.source')).write_bytes(b'changed')
        self.assertEqual(self.upload(str(uuid.uuid4()),sheet_id).status_code,422)
        self.assertEqual(self.store.summary(self.group)['total'],0)
    def test_retry_after_file_publish_before_database_insert(self):
        sheet_id = self.sheet(); item = str(uuid.uuid4())
        with patch.object(self.store,'add',side_effect=OSError('interrupted')):
            self.assertEqual(self.upload(item,sheet_id).status_code,422)
        self.assertEqual(self.upload(item,sheet_id).status_code,200)
        self.assertEqual(self.store.summary(self.group)['total'],1)

    def test_child_project_contains_sheet_provenance_and_approved_crop(self):
        import trimesh
        import zipfile
        from genie3d_api.batch_worker import run_item
        sheet_id = self.sheet(); item_id = str(uuid.uuid4())
        self.assertEqual(self.upload(item_id,sheet_id).status_code,200)
        item = self.store.claim(self.group)
        def synthetic_shape(input_path, output_path, **kwargs):
            with Image.open(input_path) as mask:
                self.assertEqual(mask.size,(100,100))
                self.assertEqual(mask.getchannel('A').getextrema(),(150,150))
            trimesh.creation.box().export(output_path)
        with patch('genie3d_api.gen_runner.release_generation_models'), patch('genie3d_api.fusion_pipeline.generate_hunyuan_prior_isolated',side_effect=synthetic_shape):
            result = run_item(str(self.store.folder(self.group)),item,BatchSettings().model_dump())
        with zipfile.ZipFile(self.store.folder(self.group)/result['project']) as archive:
            document = json.loads(archive.read('project.json'))
            provenance = document['meshes'][0]['generation']['sheet']
            self.assertEqual(provenance['source_sha256'],sheet_id)
            self.assertEqual(provenance['bounds'],[0,0,100,100])


if __name__ == '__main__': unittest.main()
