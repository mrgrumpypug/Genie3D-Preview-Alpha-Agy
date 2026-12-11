"""Behavioral batch journal, scheduler, resource ownership and HTTP contracts.

Inference is replaced explicitly; these tests must never dispatch real models.
"""
import io
import json
import tempfile
import threading
import time
import unittest
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch, Mock, AsyncMock
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from genie3d_api.batch_store import BatchStore, GROUP_FILE, file_hash
from genie3d_api.batch_scheduler import BatchScheduler, BatchCancelled, capacity, profile_key
from genie3d_api.batch_routes import router, BatchSettings
from genie3d_api.hardware_arbiter import HardwareArbiter
from genie3d_api.project_service import ProjectService

SETTINGS = BatchSettings().model_dump()
SNAP = {'ram_free_mb': 64000, 'devices': [{'id': '0', 'free_mb': 32000, 'total_mb': 32000, 'name': 'fixture'}]}


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = BatchStore(self.root / 'Groups')
        self.schedulers = []

    def tearDown(self):
        for scheduler in self.schedulers:
            scheduler.close()
        self.temp.cleanup()

    def group(self, count=3, **kwargs):
        group = self.store.create('Fixture', 'images', SETTINGS, kwargs.get('mode', 'tandem'), kwargs.get('workers', 1), kwargs.get('override', False))
        for index in range(count):
            self.store.add(group['id'], name=f'Item {index}', kind='image', source='fixture.png')
        return group['id']

    def result(self, identity, item):
        folder = self.store.folder(identity) / 'items' / item['id'] / str(item['attempt'])
        folder.mkdir(parents=True)
        (folder / 'model.glb').write_bytes(b'glb-fixture')
        (folder / 'project.genie3d').write_bytes(b'project-fixture')
        root = self.store.folder(identity)
        return {key: (folder / file).relative_to(root).as_posix() for key, file in [('project', 'project.genie3d'), ('glb', 'model.glb')]} | {
            'project_sha256': file_hash(folder / 'project.genie3d'), 'glb_sha256': file_hash(folder / 'model.glb')}

    def scheduler(self, execute=None, snapshot=None):
        scheduler = BatchScheduler(self.store, execute=execute or (lambda identity, item, *_: self.result(identity, item)),
            snapshot=snapshot or (lambda: SNAP), hardware=HardwareArbiter(), background=False, cleanup=lambda: None, validate=lambda _: None)
        self.schedulers.append(scheduler)
        return scheduler

    def drain(self, scheduler, identity):
        for _ in range(500):
            scheduler.tick()
            if self.store.summary(identity)['status'] in ('COMPLETED', 'CANCELLED'):
                return
            time.sleep(.005)
        self.fail('Scheduler did not settle')

    def test_thousands_are_paged_unique_seeded_and_durable(self):
        identity = self.group(0)
        self.store.add_prompts(identity, [('A compass', 5000), ('A robot', 5)])
        self.assertEqual(self.store.summary(identity)['total'], 5005)
        self.assertEqual(len(self.store.page(identity, 4900, 48)), 48)
        with self.store.db(identity) as db:
            self.assertEqual(db.execute('SELECT COUNT(DISTINCT seed) FROM items').fetchone()[0], 5005)
        reopened = BatchStore(self.store.root)
        self.assertEqual(reopened.page(identity, 5000, 5)[0]['prompt'], 'A robot')
        self.assertTrue((reopened.folder(identity) / GROUP_FILE).is_file())

    def test_failure_continues_then_retry_preserves_success(self):
        identity = self.group()
        failed = self.store.page(identity)[1]['id']
        def execute(identity, item, *_):
            if item['id'] == failed and item['attempt'] == 1:
                raise RuntimeError('Bad input fixture')
            return self.result(identity, item)
        scheduler = self.scheduler(execute)
        scheduler.start(identity)
        self.drain(scheduler, identity)
        self.assertEqual(self.store.summary(identity)['counts'], {'FAILED': 1, 'SUCCEEDED': 2})
        before = self.store.page(identity)[0]['result']
        scheduler.start(identity, retry_failed=True)
        self.drain(scheduler, identity)
        self.assertEqual(self.store.summary(identity)['counts'], {'SUCCEEDED': 3})
        self.assertEqual(self.store.page(identity)[0]['result'], before)

    def test_recovery_reuses_valid_success_and_restarts_missing_or_running(self):
        identity = self.group()
        first = self.store.claim(identity)
        result = self.result(identity, first)
        self.store.update_item(identity, first['id'], status='SUCCEEDED', result=result)
        second = self.store.claim(identity)
        self.store.recover(identity)
        self.assertEqual(self.store.item(identity, second['id'])['status'], 'QUEUED')
        self.assertEqual(self.store.item(identity, first['id'])['status'], 'SUCCEEDED')
        (self.store.folder(identity) / result['glb']).write_bytes(b'changed')
        self.store.recover(identity)
        self.assertEqual(self.store.item(identity, first['id'])['status'], 'QUEUED')

    def test_edited_child_project_survives_resume_and_corrupt_archive_is_requeued(self):
        identity = self.group(1)
        item = self.store.claim(identity)
        result = self.result(identity, item)
        self.store.update_item(identity, item['id'], status='SUCCEEDED', result=result)
        project = self.store.folder(identity) / result['project']
        ProjectService.save_project(str(project), {'name': 'Edited by user', 'revision': 2}, mesh_glb_bytes=b'edited-model')
        self.store.recover(identity)
        preserved = self.store.item(identity, item['id'])
        self.assertEqual(preserved['status'], 'SUCCEEDED')
        self.assertTrue(preserved['result']['project_modified'])
        with zipfile.ZipFile(project) as archive:
            self.assertEqual(json.loads(archive.read('project.json'))['name'], 'Edited by user')
        project.write_bytes(b'corrupted')
        self.store.recover(identity)
        self.assertEqual(self.store.item(identity, item['id'])['status'], 'QUEUED')

    def test_startup_recovery_finishes_unfinished_items_only(self):
        identity = self.group(3)
        first = self.store.claim(identity)
        self.store.update_item(identity, first['id'], status='SUCCEEDED', result=self.result(identity, first))
        self.store.claim(identity)  # Persist an interrupted RUNNING item.
        self.store.state(identity, 'RUNNING')
        calls = []
        scheduler = self.scheduler(lambda identity, item, *_: (calls.append(item['id']), self.result(identity, item))[1])
        scheduler.recover_startup()
        self.drain(scheduler, identity)
        self.assertNotIn(first['id'], calls)
        self.assertEqual(len(calls), 2)

    def test_parallel_recommendations_require_matching_real_qualification(self):
        path = self.root / 'qualification.json'
        key = profile_key(SETTINGS, 'images', SNAP)
        path.write_text(json.dumps({key: {'real_inference': False, 'passed': True, 'workers': 3}}))
        self.assertEqual(capacity(SETTINGS, 'images', SNAP, path)['recommended_workers'], 1)
        path.write_text(json.dumps({key: {'real_inference': True, 'passed': True, 'workers': 3}}))
        self.assertEqual(capacity(SETTINGS, 'images', SNAP, path)['recommended_workers'], 3)
        self.assertEqual(capacity({**SETTINGS, 'steps': 20}, 'images', SNAP, path)['recommended_workers'], 1)

    def test_tandem_finishes_worker_before_next(self):
        identity = self.group()
        gate = threading.Event()
        def execute(identity, item, *_):
            gate.wait(2)
            return self.result(identity, item)
        scheduler = self.scheduler(execute)
        scheduler.start(identity)
        for _ in range(3):
            scheduler.tick()
        self.assertEqual(self.store.summary(identity)['counts'], {'QUEUED': 2, 'RUNNING': 1})
        gate.set()
        self.drain(scheduler, identity)
        self.assertFalse(scheduler.hardware.locked())

    def test_parallel_single_gpu_override_and_interactive_exclusion(self):
        identity = self.group(3, mode='parallel', workers=2, override=True)
        gate = threading.Event()
        scheduler = self.scheduler(lambda identity, item, *_: (gate.wait(2), self.result(identity, item))[1])
        self.assertTrue(scheduler.hardware.acquire_exclusive('interactive'))
        scheduler.start(identity)
        scheduler.tick()
        self.assertEqual(self.store.summary(identity)['status'], 'WAITING')
        scheduler.hardware.release('interactive')
        scheduler.tick(); scheduler.tick(); scheduler.tick()
        self.assertEqual(self.store.summary(identity)['counts'], {'QUEUED': 1, 'RUNNING': 2})
        self.assertFalse(scheduler.hardware.acquire_exclusive('interactive'))
        gate.set()
        self.drain(scheduler, identity)
        self.assertTrue(scheduler.hardware.acquire_exclusive('interactive'))
        scheduler.hardware.release('interactive')

    def test_low_reported_ram_allows_dispatch_and_auto_stays_tandem(self):
        identity = self.group(mode='parallel', workers=8, override=True)
        scheduler = self.scheduler(snapshot=lambda: {**SNAP, 'ram_free_mb': 1000})
        scheduler.start(identity)
        scheduler.tick()
        self.drain(scheduler, identity)
        self.assertEqual(self.store.summary(identity)['counts'], {'SUCCEEDED': 3})
        self.assertEqual(capacity(SETTINGS, 'images', SNAP)['recommended_workers'], 1)

    def test_cancel_releases_worker_and_resume_skips_finished(self):
        identity = self.group()
        def execute(identity, item, meta, device, cancel):
            while not cancel.wait(.005):
                pass
            raise BatchCancelled('Cancelled fixture')
        scheduler = self.scheduler(execute)
        scheduler.start(identity); scheduler.tick(); scheduler.cancel(identity)
        self.drain(scheduler, identity)
        self.assertFalse(scheduler.hardware.locked())
        self.assertEqual(self.store.summary(identity)['counts'], {'CANCELLED': 3})
        scheduler.execute = lambda identity, item, *_: self.result(identity, item)
        scheduler.start(identity)
        self.drain(scheduler, identity)
        self.assertEqual(self.store.summary(identity)['counts'], {'SUCCEEDED': 3})

    def test_resource_failure_downgrades_without_quality_change(self):
        from genie3d_api.error_formatter import ReconstructionResourceError
        identity = self.group(mode='parallel', workers=3, override=True)
        def execute(identity, item, *_):
            if item['ordinal'] == 1:
                raise ReconstructionResourceError('OOM fixture')
            return self.result(identity, item)
        scheduler = self.scheduler(execute)
        scheduler.start(identity)
        self.drain(scheduler, identity)
        summary = self.store.summary(identity)
        self.assertEqual(summary['effective_workers'], 1)
        self.assertEqual(summary['settings'], SETTINGS)

    def test_pause_finishes_current_item_retains_queue_and_http_resume_skips_success(self):
        identity = self.group(2)
        gate = threading.Event()
        def execute(identity, item, *_):
            gate.wait(2)
            return self.result(identity, item)
        scheduler = self.scheduler(execute)
        app = FastAPI()
        app.include_router(router)
        with patch('genie3d_api.batch_routes.get_manager', return_value=scheduler), TestClient(app) as client:
            scheduler.start(identity)
            scheduler.tick()
            self.assertEqual(client.post(f'/batches/{identity}/pause').json()['status'], 'PAUSING')
            self.assertEqual(self.store.summary(identity)['counts'], {'QUEUED': 1, 'RUNNING': 1})
            self.assertTrue(scheduler.hardware.locked())
            owners = dict(scheduler._active)
            cancellation = scheduler._cancel[identity]
            lease = scheduler._leases[identity]
            self.assertEqual(client.post(f'/batches/{identity}/resume').status_code, 200)
            self.assertEqual(self.store.summary(identity)['status'], 'RUNNING')
            self.assertEqual(scheduler._active, owners)
            self.assertIs(scheduler._cancel[identity], cancellation)
            self.assertIs(scheduler._leases[identity], lease)
            self.assertFalse(cancellation.is_set())
            scheduler.tick()
            self.assertEqual(self.store.summary(identity)['counts'], {'QUEUED': 1, 'RUNNING': 1})
            self.assertEqual(client.post(f'/batches/{identity}/pause').json()['status'], 'PAUSING')
            gate.set()
            for _ in range(200):
                scheduler.tick()
                if not scheduler._active:
                    break
                time.sleep(.005)
            self.assertEqual(self.store.summary(identity)['status'], 'PAUSED')
            self.assertEqual(self.store.summary(identity)['counts'], {'QUEUED': 1, 'SUCCEEDED': 1})
            self.assertFalse(scheduler.hardware.locked())
            completed = next(item for item in self.store.page(identity, 0, 10) if item['status'] == 'SUCCEEDED')
            self.assertEqual(client.post(f'/batches/{identity}/resume').status_code, 200)
            self.drain(scheduler, identity)
            self.assertEqual(self.store.summary(identity)['counts'], {'SUCCEEDED': 2})
            retained = next(item for item in self.store.page(identity, 0, 10) if item['id'] == completed['id'])
            self.assertEqual(retained['attempt'], completed['attempt'])

    def test_pause_before_dispatch_and_stop_preserve_resumeable_items(self):
        identity = self.group(2)
        scheduler = self.scheduler()
        scheduler.start(identity)
        scheduler.pause(identity)
        scheduler.tick()
        self.assertEqual(self.store.summary(identity)['status'], 'PAUSED')
        self.assertEqual(self.store.summary(identity)['counts'], {'QUEUED': 2})
        self.assertFalse(scheduler.has_pending_work())
        scheduler.cancel(identity)
        self.assertEqual(self.store.summary(identity)['counts'], {'CANCELLED': 2})
        scheduler.start(identity)
        self.drain(scheduler, identity)
        self.assertEqual(self.store.summary(identity)['counts'], {'SUCCEEDED': 2})

    def test_pausing_restart_recovers_item_journal_without_dispatch(self):
        identity = self.group(2)
        self.store.claim(identity)
        self.store.state(identity, 'PAUSING')
        scheduler = self.scheduler()
        scheduler.recover_startup()
        self.assertEqual(self.store.summary(identity)['status'], 'PAUSED')
        self.assertEqual(self.store.summary(identity)['counts'], {'QUEUED': 2})
        self.assertFalse(scheduler.has_pending_work())

    def test_parallel_reservation_race_cannot_spend_same_budget(self):
        arbiter = HardwareArbiter()
        snapshot = {**SNAP, 'ram_free_mb': 0, 'devices': [{**SNAP['devices'][0], 'free_mb': 7000}]}
        with ThreadPoolExecutor(8) as pool:
            granted = list(pool.map(lambda i: arbiter.acquire_batch(str(i), '0', 4096, 3072, snapshot, max_workers=8)[0], range(8)))
        self.assertEqual(sum(granted), 2)
        arbiter.release('wrong')
        self.assertTrue(arbiter.locked())

    def test_missing_dependencies_pause_before_items_or_workers_start(self):
        identity = self.group()
        manager = self.scheduler()
        manager.validate = BatchScheduler._validate
        with patch('genie3d_api.gen_runner.WEIGHTS_PATH', str(self.root / 'missing-models')):
            with self.assertRaisesRegex(ValueError, 'shape weights'):
                manager.start(identity)
        self.assertEqual(self.store.summary(identity)['status'], 'PAUSED')
        self.assertEqual(self.store.summary(identity)['counts'], {'QUEUED': 3})
        self.assertFalse(manager.hardware.locked())

    def test_second_backend_cannot_resume_or_cancel_a_live_group(self):
        identity = self.group()
        first, second = self.scheduler(), self.scheduler()
        first.start(identity)
        with self.assertRaisesRegex(ValueError, 'Another backend owns'):
            second.start(identity)
        with self.assertRaisesRegex(ValueError, 'Another backend owns'):
            second.cancel(identity)
        self.assertEqual(self.store.summary(identity)['counts'], {'QUEUED': 3})
        first.close()
        second.start(identity)
        self.drain(second, identity)
        self.assertEqual(self.store.summary(identity)['counts'], {'SUCCEEDED': 3})

    def test_progress_callbacks_are_not_lost_behind_log_throttling(self):
        identity = self.group(1); item = self.store.claim(identity); manager = self.scheduler()
        def isolated(*args, **kwargs):
            kwargs['log']('Preparing')
            kwargs['progress'](.4)
            self.assertEqual(self.store.item(identity, item['id'])['progress'], .4)
            kwargs['log']('Diffusion Sampling: 50%|fixture|5/10')
            self.assertAlmostEqual(self.store.item(identity, item['id'])['progress'], .615)
            kwargs['progress'](.2)
            self.assertAlmostEqual(self.store.item(identity, item['id'])['progress'], .615)
            return self.result(identity, item)
        with patch('genie3d_api.isolated_worker.run_isolated', side_effect=isolated):
            manager._execute(identity, item, self.store.metadata(identity), '0', threading.Event())

    def test_native_retry_keeps_seed_and_original_attempt_with_one_thread(self):
        from genie3d_api.error_formatter import ReconstructionWorkerCrash
        identity = self.group(1); item = self.store.claim(identity); manager = self.scheduler()
        calls = []
        def isolated(*args, **kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                raise ReconstructionWorkerCrash('native fixture')
            return self.result(identity, kwargs['args'][1])
        with patch('genie3d_api.isolated_worker.run_isolated', side_effect=isolated):
            manager._execute(identity, item, self.store.metadata(identity), '0', threading.Event())
        self.assertEqual([call['cpu_threads'] for call in calls], [2, 1])
        self.assertEqual([call['args'][1]['seed'] for call in calls], [item['seed'], item['seed']])
        self.assertEqual(self.store.item(identity, item['id'])['attempt'], 2)

    def test_multiple_gpu_reservations_are_independent(self):
        arbiter = HardwareArbiter()
        snapshot = {'ram_free_mb': 64000, 'devices': [{'id': '0', 'free_mb': 5000}, {'id': '1', 'free_mb': 5000}]}
        self.assertTrue(arbiter.acquire_batch('one', '0', 4096, 3072, snapshot, max_workers=8)[0])
        self.assertFalse(arbiter.acquire_batch('two', '0', 4096, 3072, snapshot, max_workers=8)[0])
        self.assertTrue(arbiter.acquire_batch('two', '1', 4096, 3072, snapshot, max_workers=8)[0])

    def test_qualified_auto_parallel_does_not_count_running_gpu_as_lost_capacity(self):
        initial = {'ram_free_mb': 64000, 'devices': [
            {'id': '0', 'name': 'GPU A', 'free_mb': 5000, 'total_mb': 5000},
            {'id': '1', 'name': 'GPU B', 'free_mb': 5000, 'total_mb': 5000}]}
        identity = self.group(2, mode='parallel', workers=2, override=False)
        (self.store.root / 'parallel-profiles.json').write_text(json.dumps({profile_key(SETTINGS, 'images', initial):
            {'real_inference': True, 'passed': True, 'workers': 2}}))
        gate = threading.Event()
        def snapshot():
            if not scheduler._active:
                return initial
            return {**initial, 'devices': [{**initial['devices'][0], 'free_mb': 1500}, initial['devices'][1]]}
        scheduler = self.scheduler(lambda identity, item, *_: (gate.wait(2), self.result(identity, item))[1], snapshot)
        scheduler.start(identity); scheduler.tick(); scheduler.tick()
        self.assertEqual(self.store.summary(identity)['counts'], {'RUNNING': 2})
        self.assertEqual({lease.device for lease in scheduler.hardware.reservations()}, {'0', '1'})
        gate.set(); self.drain(scheduler, identity)

    def test_standard_project_path_packaging_keeps_provenance_and_masks(self):
        import trimesh
        mesh = self.root / 'model.glb'
        trimesh.creation.box().export(mesh)
        image = self.root / 'source.png'
        Image.new('RGBA', (16, 16), (90, 80, 70, 128)).save(image)
        project = self.root / 'child.genie3d'
        state = {'name': 'Child', 'active_mesh_id': 'mesh_01',
                 'meshes': [{'id': 'mesh_01', 'generation': {'seed': 123, 'batch_id': 'fixture'}}]}
        ProjectService.save_project(str(project), state, source_image_path=str(image),
            concept_image_paths=[str(image)], concept_mask_bytes_list=[image.read_bytes()], mesh_paths_list=[str(mesh)])
        with zipfile.ZipFile(project) as archive:
            self.assertIsNone(archive.testzip())
            document = json.loads(archive.read('project.json'))
            self.assertEqual(document['meshes'][0]['generation']['seed'], 123)
            self.assertEqual(archive.read(document['meshes'][0]['path']), mesh.read_bytes())
            self.assertIn('mask_path', document['concepts'][0])
        self.assertEqual(ProjectService.load_project(str(project))['manifest']['format_version'], 2)

    def test_http_import_paging_validation_and_artifact_allowlist(self):
        app = FastAPI(); app.include_router(router)
        client = TestClient(app)
        manager = self.scheduler()
        image = io.BytesIO(); Image.new('RGB', (20, 20)).save(image, format='PNG')
        with patch('genie3d_api.batch_routes.get_manager', return_value=manager):
            response = client.post('/batches', json={'name': 'HTTP', 'input_kind': 'images'})
            self.assertEqual(response.status_code, 200, response.text)
            identity = response.json()['id']
            response = client.post(f'/batches/{identity}/images', files={'image': ('a.png', image.getvalue(), 'image/png')})
            self.assertEqual(response.status_code, 200, response.text)
            item = response.json()['id']
            self.assertEqual(client.get(f'/batches/{identity}/items/{item}/preview').status_code, 200)
            self.assertEqual(client.get(f'/batches/{identity}/items/{item}/source.upload').status_code, 422)
            self.assertEqual(client.post(f'/batches/{identity}/images', files={'image': ('bad.png', b'bad')}).status_code, 422)
            self.assertEqual(client.get(f'/batches/{identity}?limit=201').status_code, 422)
            inspected = client.get(f'/batches/{identity}?offset=0&limit=200')
            self.assertEqual(inspected.status_code, 200)
            self.assertEqual(inspected.json()['directory'], str(self.store.folder(identity)))
            self.assertEqual(len(inspected.json()['items']), 1)
            self.assertEqual(client.get('/batches/not-a-uuid').status_code, 422)

    def test_http_prompt_expansion_and_group_library_discovery(self):
        from genie3d_api.project_library import router as library_router
        app = FastAPI(); app.include_router(router); app.include_router(library_router)
        client = TestClient(app); manager = self.scheduler()
        with patch('genie3d_api.batch_routes.get_manager', return_value=manager), patch('genie3d_api.batch_scheduler.get_manager', return_value=manager):
            response = client.post('/batches', json={'name': 'Variations', 'input_kind': 'prompts', 'prompts': [{'prompt': 'A robot', 'count': 4}, {'prompt': 'A compass', 'count': 1}]})
            self.assertEqual(response.status_code, 200, response.text)
            identity = response.json()['id']
            items = client.get(f'/batches/{identity}').json()['items']
            self.assertEqual(len({i['seed'] for i in items}), 5)
            library = client.post('/project/library/list', data={'folder': str(self.root), 'known_paths': '[]'}).json()
            self.assertEqual(library['projects'][0]['kind'], 'group')
            self.assertEqual(library['projects'][0]['groupId'], identity)
            self.assertEqual(client.post('/batches', json={'name': 'Bad', 'input_kind': 'prompts', 'prompts': [{'prompt': ' ', 'count': 1}]}).status_code, 422)

    def test_live_prompt_preview_is_atomic_bounded_and_current_attempt_only(self):
        from genie3d_api.batch_worker import publish_preview
        group = self.store.create('Live preview', 'prompts', SETTINGS, 'tandem', 1, False)
        identity = group['id']
        self.store.add_prompts(identity, [('A robot', 1)])
        item = self.store.page(identity)[0]
        self.store.update_item(identity, item['id'], status='RUNNING', attempt=1)
        folder = self.store.folder(identity) / 'items' / item['id'] / 'attempt-0001'
        folder.mkdir(parents=True)
        target = folder / 'preview.png'
        app = FastAPI(); app.include_router(router)
        client = TestClient(app)
        with patch('genie3d_api.batch_routes.get_manager', return_value=self.scheduler()):
            endpoint = f'/batches/{identity}/items/{item["id"]}/preview'
            self.assertEqual(client.get(endpoint).status_code, 404)
            publish_preview(Image.new('RGBA', (1600, 800), 'red'), target)
            response = client.get(endpoint)
            self.assertEqual(response.status_code, 200)
            with Image.open(io.BytesIO(response.content)) as preview:
                self.assertEqual(preview.size, (320, 160))
            self.assertFalse(target.with_suffix('.png.tmp').exists())
            publish_preview(Image.new('RGBA', (400, 800), 'blue'), target)
            with Image.open(io.BytesIO(client.get(endpoint).content)) as preview:
                self.assertEqual(preview.size, (120, 240))
            self.store.update_item(identity, item['id'], attempt=2)
            self.assertEqual(client.get(endpoint).status_code, 404, 'old attempts must not appear as a new result')

    def test_item_pipeline_preserves_input_settings_seed_and_standard_project(self):
        import trimesh
        from genie3d_api.batch_worker import run_item
        identity = self.group(1)
        item = self.store.claim(identity)
        source = self.store.folder(identity) / 'fixture.png'
        Image.new('RGBA', (24, 20), (80, 120, 200, 128)).save(source)
        def shape(input_path, output_path, **kwargs):
            self.assertEqual(kwargs['seed'], item['seed'])
            self.assertEqual(kwargs['steps'], 40)
            self.assertTrue(Path(input_path).is_file())
            trimesh.creation.box().export(output_path)
            return {'seed': kwargs['seed']}
        with patch('genie3d_api.gen_runner.release_generation_models'), patch('genie3d_api.fusion_pipeline.generate_hunyuan_prior_isolated', side_effect=shape):
            result = run_item(str(self.store.folder(identity)), item, SETTINGS)
        with zipfile.ZipFile(self.store.folder(identity) / result['project']) as archive:
            document = json.loads(archive.read('project.json'))
            self.assertEqual(document['meshes'][0]['generation']['seed'], item['seed'])
            self.assertEqual(document['meshes'][0]['generation']['batch_item_id'], item['id'])
        self.assertTrue(source.exists())

    def test_prompt_pipeline_runs_concept_isolation_and_mesh_with_recorded_seed(self):
        import trimesh
        from genie3d_api.batch_worker import run_item
        from genie3d_api.concept_generator import ConceptResult
        group = self.store.create('Prompt fixture', 'prompts', SETTINGS, 'tandem', 1, False)
        identity = group['id']
        self.store.add_prompts(identity, [('A brass compass', 1)])
        item = self.store.claim(identity)
        original = io.BytesIO(); Image.new('RGB', (24, 20), 'white').save(original, format='PNG')
        cutout = io.BytesIO(); Image.new('RGBA', (24, 20), (80, 120, 200, 128)).save(cutout, format='PNG')
        stages = []
        def concept(prompt, **kwargs):
            stages.append('concept')
            self.assertEqual(prompt, item['prompt']); self.assertEqual(kwargs['seed'], item['seed'])
            return ConceptResult(original.getvalue(), item['seed'], {'view_mode': 'auto'}, SETTINGS['concept_model'])
        def segment(raw, **kwargs):
            stages.append('isolate')
            self.assertEqual(raw, original.getvalue()); self.assertEqual(kwargs['engine_id'], 'birefnet_general')
            return cutout.getvalue(), {}
        def shape(input_path, output_path, **kwargs):
            stages.append('mesh')
            self.assertEqual(kwargs['seed'], item['seed'])
            trimesh.creation.box().export(output_path)
            return {'seed': kwargs['seed']}
        with patch('genie3d_api.concept_generator.generate_2d_concept', side_effect=concept), \
             patch('genie3d_api.segmentation.remove_background', side_effect=segment), \
             patch('genie3d_api.gen_runner.release_generation_models', side_effect=lambda: stages.append('release')), \
             patch('genie3d_api.fusion_pipeline.generate_hunyuan_prior_isolated', side_effect=shape):
            result = run_item(str(self.store.folder(identity)), item, SETTINGS)
        self.assertEqual(stages, ['concept', 'release', 'isolate', 'release', 'mesh', 'release'])
        with zipfile.ZipFile(self.store.folder(identity) / result['project']) as archive:
            document = json.loads(archive.read('project.json'))
            self.assertEqual(document['prompt'], item['prompt'])
            self.assertEqual(document['concepts'][0]['view_plan'], {'view_mode': 'auto'})
            self.assertEqual(document['meshes'][0]['generation']['concept_model'], SETTINGS['concept_model'])

    def test_real_subprocess_batch_allowlist_and_explicit_gpu_environment(self):
        from genie3d_api.isolated_worker import run_isolated
        with ThreadPoolExecutor(2) as pool:
            outputs = list(pool.map(lambda device: run_isolated('genie3d_api.isolated_worker:_selftest_target',
                kwargs={'fail': 'environment'}, cuda_device=device, work_dir=self.root / 'workers'), ['3', '7']))
        self.assertEqual([o['cuda_visible_devices'] for o in outputs], ['3', '7'])
        with self.assertRaisesRegex(RuntimeError, 'id'):
            run_isolated('genie3d_api.batch_worker:run_item', args=[str(self.root), {}, SETTINGS], work_dir=self.root / 'workers')

    def test_segmentation_cannot_allocate_during_batch_reservation(self):
        from genie3d_api.server import app
        from genie3d_api.hardware_arbiter import arbiter
        owner = 'test-batch-lease'
        self.assertTrue(arbiter.acquire_batch(owner, '0', 4096, 3072, SNAP, max_workers=8)[0])
        try:
            with patch('genie3d_api.segmentation.remove_background') as segment:
                response = TestClient(app).post('/segment_sam2', files={'image': ('fixture.png', b'not-decoded')})
                self.assertEqual(response.status_code, 409)
                segment.assert_not_called()
        finally:
            arbiter.release(owner)

    def test_default_and_installed_api_lifecycles_start_and_stop_batch_owner(self):
        from genie3d_api import server, installer_setup
        with patch.object(server, 'begin_batch_recovery') as start, patch.object(server, 'stop_batches', new_callable=AsyncMock) as stop:
            with TestClient(server.app) as client:
                self.assertEqual(client.get('/health').status_code, 200)
            start.assert_called_once(); stop.assert_awaited_once()
        backend = SimpleNamespace(stop_batches=AsyncMock())
        with patch.object(installer_setup, '_backend', backend):
            with TestClient(installer_setup.app):
                pass
            backend.stop_batches.assert_awaited_once()
        import sys
        with patch.object(installer_setup, '_backend', None), patch.object(installer_setup, 'app') as installed_app, \
             patch.object(server, 'begin_batch_recovery') as begin, patch.object(sys, 'executable', sys.executable), \
             patch.object(installer_setup, 'RUNTIME_SITE', Path(sys.path[0])), patch.object(installer_setup, 'RUNTIME', Path(sys.executable).parent):
            installer_setup.activate_backend()
            installed_app.mount.assert_called_once_with('/', server.app)
            begin.assert_called_once()

    def test_prompt_batch_admits_on_8gb_gpu_without_false_vram_stall(self):
        # Reproduces Bug #5: RTX 4060 Laptop 8 GiB (~7874 MiB free via nvidia-smi,
        # ~7106 MiB free via torch WDDM) with FLUX.2 klein 4B/9B (tested_vram_mb 7420/7600,
        # cpu_offload='selective') previously deadlocked on tested_vram_mb + 512 (> 7874).
        for free_mb in (7874.0, 7106.0, 6200.0):
            snap_8gb = {'ram_free_mb': 6500.0, 'ram_total_mb': 16011.0, 'devices': [
                {'id': 'GPU-rtx4060', 'name': 'NVIDIA GeForce RTX 4060 Laptop GPU', 'free_mb': free_mb, 'total_mb': 8188.0}]}
            for concept_model in ('flux2-klein-4b', 'flux2-klein-9b'):
                settings = {**SETTINGS, 'concept_model': concept_model}
                cap = capacity(settings, 'prompts', snap_8gb)
                self.assertEqual(cap['estimated_capacity'], 1, (free_mb, concept_model))
                self.assertEqual(cap['recommended_workers'], 1, (free_mb, concept_model))
                group = self.store.create(f'Prompt 8GB {concept_model}', 'prompts', settings, 'tandem', 1, False)
                identity = group['id']
                self.store.add_prompts(identity, [('Panda with a hat', 5)])
                scheduler = self.scheduler(snapshot=lambda s=snap_8gb: s)
                scheduler.start(identity)
                self.drain(scheduler, identity)
                summary = self.store.summary(identity)
                self.assertEqual(summary['status'], 'COMPLETED')
                self.assertEqual(summary['counts'], {'SUCCEEDED': 5})
                self.assertEqual(summary['message'], '')
                self.assertFalse(scheduler.hardware.locked())

    def test_8gb_gpu_prevents_second_concurrent_prompt_worker_and_keeps_running_status(self):
        snap_8gb = {'ram_free_mb': 6500.0, 'ram_total_mb': 16011.0, 'devices': [
            {'id': 'GPU-rtx4060', 'name': 'NVIDIA GeForce RTX 4060 Laptop GPU', 'free_mb': 7874.0, 'total_mb': 8188.0}]}
        group = self.store.create('Parallel 8GB prompt', 'prompts', SETTINGS, 'parallel', 2, True)
        identity = group['id']
        self.store.add_prompts(identity, [('Panda with a hat', 3)])
        gate = threading.Event()
        scheduler = self.scheduler(lambda gid, item, *_: (gate.wait(2), self.result(gid, item))[1], snapshot=lambda: snap_8gb)
        scheduler.start(identity)
        for _ in range(4):
            scheduler.tick()
        summary = self.store.summary(identity)
        # Only 1 worker may run concurrently on 8 GiB, and the active group must stay RUNNING (not flip to WAITING).
        self.assertEqual(summary['counts'], {'RUNNING': 1, 'QUEUED': 2})
        self.assertEqual(summary['status'], 'RUNNING')
        gate.set()
        self.drain(scheduler, identity)
        self.assertEqual(self.store.summary(identity)['counts'], {'SUCCEEDED': 3})

    def test_genuinely_starved_gpu_waits_then_resumes_when_vram_frees(self):
        starved = {'ram_free_mb': 6500.0, 'ram_total_mb': 16011.0, 'devices': [
            {'id': 'GPU-rtx4060', 'name': 'RTX 4060', 'free_mb': 1200.0, 'total_mb': 8188.0}]}
        ready = {'ram_free_mb': 6500.0, 'ram_total_mb': 16011.0, 'devices': [
            {'id': 'GPU-rtx4060', 'name': 'RTX 4060', 'free_mb': 7874.0, 'total_mb': 8188.0}]}
        self.assertEqual(capacity(SETTINGS, 'prompts', starved)['estimated_capacity'], 0)
        current = [starved]
        group = self.store.create('Starved prompt', 'prompts', SETTINGS, 'tandem', 1, False)
        identity = group['id']
        self.store.add_prompts(identity, [('Panda with a hat', 2)])
        scheduler = self.scheduler(snapshot=lambda: current[0])
        scheduler.start(identity)
        scheduler.tick()
        waiting = self.store.summary(identity)
        self.assertEqual(waiting['status'], 'WAITING')
        self.assertIn('512 MiB', waiting['message'])
        self.assertEqual(waiting['counts'], {'QUEUED': 2})
        current[0] = ready
        self.drain(scheduler, identity)
        self.assertEqual(self.store.summary(identity)['status'], 'COMPLETED')
        self.assertEqual(self.store.summary(identity)['counts'], {'SUCCEEDED': 2})

    def test_tandem_prompt_progression_advances_strictly_one_by_one_with_clean_stages(self):
        snap_8gb = {'ram_free_mb': 6500.0, 'ram_total_mb': 16011.0, 'devices': [
            {'id': 'GPU-rtx4060', 'name': 'RTX 4060', 'free_mb': 7874.0, 'total_mb': 8188.0}]}
        group = self.store.create('Tandem 5', 'prompts', SETTINGS, 'tandem', 1, False)
        identity = group['id']
        self.store.add_prompts(identity, [(f'Panda {i}', 1) for i in range(1, 6)])
        started = [threading.Event() for _ in range(5)]
        release = [threading.Event() for _ in range(5)]
        order = []
        def execute(gid, item, *_):
            idx = item['ordinal'] - 1
            order.append(item['ordinal'])
            started[idx].set()
            release[idx].wait(5)
            return self.result(gid, item)
        scheduler = self.scheduler(execute, snapshot=lambda: snap_8gb)
        scheduler.start(identity)
        for idx in range(5):
            scheduler.tick()
            self.assertTrue(started[idx].wait(2), f'Item {idx + 1} did not start')
            items = self.store.page(identity)
            for j, entry in enumerate(items):
                if j < idx:
                    self.assertEqual(entry['status'], 'SUCCEEDED')
                    self.assertEqual(entry['progress'], 1.0)
                    self.assertEqual(entry['stage'], 'Saved')
                elif j == idx:
                    self.assertEqual(entry['status'], 'RUNNING')
                    self.assertEqual(entry['stage'], 'Starting')
                else:
                    self.assertEqual(entry['status'], 'QUEUED')
                    self.assertEqual(entry['progress'], 0)
                    self.assertEqual(entry['stage'], '')
            release[idx].set()
            # Wait for this item's future to complete before ticking to the next item.
            for _ in range(200):
                if all(future.done() for future, _ in list(scheduler._active.values())):
                    break
                time.sleep(.005)
        self.drain(scheduler, identity)
        self.assertEqual(order, [1, 2, 3, 4, 5])
        self.assertEqual(self.store.summary(identity)['status'], 'COMPLETED')
        self.assertFalse(scheduler.hardware.locked())

    def test_milestone_stages_bypass_throttle_and_ignore_host_telemetry_noise(self):
        identity = self.group(1)
        item = self.store.claim(identity)
        self.assertEqual(item['stage'], 'Starting')
        manager = self.scheduler()
        def isolated(*args, **kwargs):
            kwargs['log']('Host memory telemetry: available=1234 bytes, commit=5678; no predictive RAM cutoff.')
            self.assertEqual(self.store.item(identity, item['id'])['stage'], 'Starting')
            kwargs['log']('Generating concept image')
            self.assertEqual(self.store.item(identity, item['id'])['stage'], 'Generating concept image')
            kwargs['log']('Concept image ready')
            self.assertEqual(self.store.item(identity, item['id'])['stage'], 'Concept image ready')
            kwargs['log']('Isolating subject')
            self.assertEqual(self.store.item(identity, item['id'])['stage'], 'Isolating subject')
            return self.result(identity, item)
        with patch('genie3d_api.isolated_worker.run_isolated', side_effect=isolated):
            manager._execute(identity, item, self.store.metadata(identity), '0', threading.Event())

    def test_prompt_worker_relays_concept_progress_and_ready_stage(self):
        import trimesh
        from genie3d_api import reference_progress
        from genie3d_api.batch_worker import run_item
        from genie3d_api.concept_generator import ConceptResult
        group = self.store.create('Concept progress', 'prompts', SETTINGS, 'tandem', 1, False)
        identity = group['id']
        self.store.add_prompts(identity, [('A brass compass', 1)])
        item = self.store.claim(identity)
        original = io.BytesIO(); Image.new('RGB', (24, 20), 'white').save(original, format='PNG')
        cutout = io.BytesIO(); Image.new('RGBA', (24, 20), (80, 120, 200, 128)).save(cutout, format='PNG')
        logged, progresses = [], []
        def concept(prompt, **kwargs):
            reference_progress.report('generating', 2, 4)
            time.sleep(.35)
            return ConceptResult(original.getvalue(), item['seed'], {'view_mode': 'auto'}, SETTINGS['concept_model'])
        def shape(input_path, output_path, **kwargs):
            trimesh.creation.box().export(output_path)
            return {'seed': kwargs['seed']}
        with patch('genie3d_api.concept_generator.generate_2d_concept', side_effect=concept), \
             patch('genie3d_api.segmentation.remove_background', return_value=(cutout.getvalue(), {})), \
             patch('genie3d_api.gen_runner.release_generation_models'), \
             patch('genie3d_api.fusion_pipeline.generate_hunyuan_prior_isolated', side_effect=shape):
            run_item(str(self.store.folder(identity)), item, SETTINGS, log=logged.append, progress=progresses.append)
        self.assertIn('Generating image · 2/4 steps', logged)
        self.assertIn('Concept image ready', logged)
        self.assertTrue(any(0.03 < p < 0.10 for p in progresses), progresses)
        self.assertIn(0.10, progresses)

    def test_memory_snapshot_avoids_initializing_cuda_when_torch_imported_idle(self):
        import sys
        from genie3d_api.hardware_arbiter import memory_snapshot
        fake_cuda = SimpleNamespace(
            is_initialized=lambda: False,
            is_available=lambda: True,
            mem_get_info=Mock(side_effect=AssertionError('must not initialize CUDA context')),
        )
        fake_torch = SimpleNamespace(cuda=fake_cuda)
        smi = SimpleNamespace(stdout='0, GPU-test-uuid, RTX 4060, 7874, 8188\n')
        with patch.dict(sys.modules, {'torch': fake_torch}), \
             patch('genie3d_api.hardware_arbiter.subprocess.run', return_value=smi) as run_smi:
            snap = memory_snapshot()
        run_smi.assert_called_once()
        self.assertEqual(len(snap['devices']), 1)
        self.assertEqual(snap['devices'][0]['free_mb'], 7874.0)
        self.assertEqual(snap['devices'][0]['total_mb'], 8188.0)

    def test_second_batch_reports_active_batch_wait_reason_instead_of_interactive(self):
        snap_8gb = {'ram_free_mb': 6500.0, 'ram_total_mb': 16011.0, 'devices': [
            {'id': 'GPU-rtx4060', 'name': 'RTX 4060', 'free_mb': 7874.0, 'total_mb': 8188.0}]}
        first_group = self.store.create('Earlier batch', 'prompts', SETTINGS, 'tandem', 1, False)
        second_group = self.store.create('Newer batch', 'prompts', SETTINGS, 'tandem', 1, False)
        self.store.add_prompts(first_group['id'], [('Panda A', 1)])
        self.store.add_prompts(second_group['id'], [('Panda B', 1)])
        gate = threading.Event()
        scheduler = self.scheduler(lambda gid, item, *_: (gate.wait(2), self.result(gid, item))[1], snapshot=lambda: snap_8gb)
        scheduler.start(first_group['id'])
        scheduler.tick()
        self.assertEqual(self.store.summary(first_group['id'])['counts'], {'RUNNING': 1})
        scheduler.start(second_group['id'])
        scheduler.tick()
        waiting = self.store.summary(second_group['id'])
        self.assertEqual(waiting['status'], 'WAITING')
        self.assertIn('Earlier batch', waiting['message'])
        self.assertNotIn('interactive', waiting['message'].lower())
        gate.set()
        self.drain(scheduler, first_group['id'])
        self.drain(scheduler, second_group['id'])
        self.assertEqual(self.store.summary(second_group['id'])['status'], 'COMPLETED')

    def test_background_preload_completes_boot_status_while_batch_reservation_active(self):
        import sys
        from genie3d_api import server
        from genie3d_api.hardware_arbiter import arbiter
        owner = 'test-boot-batch-lease'
        self.assertTrue(arbiter.acquire_batch(owner, '0', 4096, 3072, SNAP, max_workers=8)[0])
        prev = (server.BOOT_PROGRESS, server.BOOT_STATUS, server.BOOT_ERROR)
        try:
            server.BOOT_PROGRESS = 0
            server.BOOT_STATUS = 'Starting API Server...'
            server.BOOT_ERROR = None
            with patch.object(server.time, 'sleep'), \
                 patch.dict(sys.modules, {'genie3d_api.sam2_segmentation': SimpleNamespace(), 'genie3d_api.gen_runner': SimpleNamespace()}), \
                 patch('genie3d_api.orchestrator.model_orchestrator.get_orchestrator',
                       return_value=SimpleNamespace(is_busy=lambda: False)):
                server._background_preload()
            self.assertEqual(server.BOOT_PROGRESS, 100)
            self.assertEqual(server.BOOT_STATUS, 'API Ready')
            self.assertIsNone(server.BOOT_ERROR)
        finally:
            arbiter.release(owner)
            server.BOOT_PROGRESS, server.BOOT_STATUS, server.BOOT_ERROR = prev

    def test_two_stage_concepts_then_selective_generate_3d_via_worker_and_http(self):
        import trimesh
        from genie3d_api.batch_worker import run_item
        from genie3d_api.concept_generator import ConceptResult
        snap_8gb = {'ram_free_mb': 6500.0, 'ram_total_mb': 16011.0, 'devices': [
            {'id': 'GPU-rtx4060', 'name': 'RTX 4060', 'free_mb': 7874.0, 'total_mb': 8188.0}]}
        original = io.BytesIO(); Image.new('RGB', (32, 32), 'white').save(original, format='PNG')
        cutout = io.BytesIO(); Image.new('RGBA', (32, 32), (80, 120, 200, 128)).save(cutout, format='PNG')
        concept_calls, mesh_calls = [], []

        def fake_concept(prompt, **kwargs):
            concept_calls.append(prompt)
            return ConceptResult(original.getvalue(), kwargs['seed'], {'view_mode': 'auto'}, SETTINGS['concept_model'])

        def fake_shape(input_path, output_path, **kwargs):
            mesh_calls.append((kwargs['steps'], kwargs['octree_res']))
            trimesh.creation.box().export(output_path)
            return {'seed': kwargs['seed']}

        def execute(identity, item, meta, device, cancel):
            with patch('genie3d_api.concept_generator.generate_2d_concept', side_effect=fake_concept), \
                 patch('genie3d_api.segmentation.remove_background', return_value=(cutout.getvalue(), {})), \
                 patch('genie3d_api.gen_runner.release_generation_models'), \
                 patch('genie3d_api.fusion_pipeline.generate_hunyuan_prior_isolated', side_effect=fake_shape):
                return run_item(str(self.store.folder(identity)), item, meta['settings'])

        manager = self.scheduler(execute=execute, snapshot=lambda: snap_8gb)
        app = FastAPI(); app.include_router(router)
        client = TestClient(app)

        with patch('genie3d_api.batch_routes.get_manager', return_value=manager), \
             patch('genie3d_api.batch_scheduler.get_manager', return_value=manager):
            created = client.post('/batches', json={
                'name': 'Warhammer two-stage', 'input_kind': 'prompts', 'stop_after_concepts': True,
                'prompts': [{'prompt': 'Soldier A', 'count': 1}, {'prompt': 'Soldier B', 'count': 1}, {'prompt': 'Soldier C', 'count': 1}],
            })
            self.assertEqual(created.status_code, 200, created.text)
            self.assertTrue(created.json()['stop_after_concepts'])
            identity = created.json()['id']

            self.assertEqual(client.post(f'/batches/{identity}/start').status_code, 200)
            for _ in range(500):
                manager.tick()
                if self.store.summary(identity)['status'] == 'AWAITING_3D':
                    break
                time.sleep(.005)
            stage1 = self.store.summary(identity)
            self.assertEqual(stage1['status'], 'AWAITING_3D')
            self.assertEqual(stage1['counts'], {'CONCEPT_READY': 3})
            self.assertEqual(len(concept_calls), 3)
            self.assertEqual(len(mesh_calls), 0)

            items = client.get(f'/batches/{identity}').json()['items']
            for entry in items:
                self.assertEqual(entry['status'], 'CONCEPT_READY')
                self.assertEqual(entry['result']['phase'], 'concepts')
                self.assertNotIn('project', entry['result'])
                self.assertEqual(client.get(f'/batches/{identity}/items/{entry["id"]}/preview').status_code, 200)

            # Startup recovery must NOT auto-start an AWAITING_3D group.
            manager.recover_startup()
            self.assertEqual(self.store.summary(identity)['status'], 'AWAITING_3D')

            # Generate 3D for only items 1 & 2 with updated settings and parallel mode.
            gen_partial = client.post(f'/batches/{identity}/generate-3d', json={
                'item_ids': [items[0]['id'], items[1]['id']],
                'mode': 'parallel',
                'settings': {'steps': 25, 'octree_resolution': 256},
            })
            self.assertEqual(gen_partial.status_code, 200, gen_partial.text)
            body = gen_partial.json()
            self.assertEqual(body['mode'], 'parallel')
            self.assertEqual(body['effective_workers'], 2)
            self.assertEqual(body['settings']['steps'], 25)
            # Preview remains available while queued for Stage 2.
            self.assertEqual(client.get(f'/batches/{identity}/items/{items[0]["id"]}/preview').status_code, 200)

            for _ in range(500):
                manager.tick()
                if self.store.summary(identity)['status'] == 'AWAITING_3D':
                    break
                time.sleep(.005)
            after_partial = self.store.summary(identity)
            self.assertEqual(after_partial['status'], 'AWAITING_3D')
            self.assertEqual(after_partial['counts'], {'SUCCEEDED': 2, 'CONCEPT_READY': 1})
            # Stage 2 must NOT regenerate concepts.
            self.assertEqual(len(concept_calls), 3)
            self.assertEqual(mesh_calls, [(25, 256), (25, 256)])

            # Omitting item_ids processes remaining CONCEPT_READY item(s) in tandem.
            gen_rest = client.post(f'/batches/{identity}/generate-3d', json={'mode': 'tandem'})
            self.assertEqual(gen_rest.status_code, 200, gen_rest.text)
            self.assertEqual(gen_rest.json()['effective_workers'], 1)
            self.drain(manager, identity)
            final = self.store.summary(identity)
            self.assertEqual(final['status'], 'COMPLETED')
            self.assertEqual(final['counts'], {'SUCCEEDED': 3})
            self.assertEqual(len(concept_calls), 3)
            self.assertEqual(len(mesh_calls), 3)

    def test_stage_mesh_capacity_and_simultaneous_parallel_on_8gb_gpu(self):
        for free_mb in (7874.0, 7106.0):
            snap_8gb = {'ram_free_mb': 6500.0, 'ram_total_mb': 16011.0, 'devices': [
                {'id': 'GPU-rtx4060', 'name': 'RTX 4060', 'free_mb': free_mb, 'total_mb': 8188.0}]}
            cap_mesh_256 = capacity(SETTINGS, 'prompts', snap_8gb, stage='mesh')
            self.assertEqual(cap_mesh_256['estimated_capacity'], 2)
            self.assertEqual(cap_mesh_256['simultaneous_workers'], 2)
            self.assertEqual(cap_mesh_256['stage'], 'mesh')
            cap_mesh_512 = capacity({**SETTINGS, 'octree_res': 512}, 'prompts', snap_8gb, stage='mesh')
            self.assertEqual(cap_mesh_512['simultaneous_workers'], 1)
            cap_concepts = capacity(SETTINGS, 'prompts', snap_8gb, stage='concepts')
            self.assertEqual(cap_concepts['simultaneous_workers'], 1)

        snap_8gb = {'ram_free_mb': 6500.0, 'ram_total_mb': 16011.0, 'devices': [
            {'id': 'GPU-rtx4060', 'name': 'RTX 4060', 'free_mb': 7874.0, 'total_mb': 8188.0}]}
        group = self.store.create('Simultaneous mesh', 'prompts', SETTINGS, 'tandem', 1, False, stop_after_concepts=True)
        identity = group['id']
        self.store.add_prompts(identity, [('Item A', 1), ('Item B', 1), ('Item C', 1)])
        for entry in self.store.page(identity):
            self.store.update_item(identity, entry['id'], status='CONCEPT_READY', progress=1,
                                   result={'phase': 'concepts', 'concept': 'c.png', 'preview': 'p.png', 'concept_sha256': 'x'})
        self.store.state(identity, 'AWAITING_3D')
        gate = threading.Event()
        scheduler = self.scheduler(lambda gid, item, *_: (gate.wait(2), self.result(gid, item))[1], snapshot=lambda: snap_8gb)
        scheduler.generate_3d(identity, mode='parallel')
        for _ in range(4):
            scheduler.tick()
        summary = self.store.summary(identity)
        self.assertEqual(summary['effective_workers'], 2)
        self.assertEqual(summary['counts'], {'RUNNING': 2, 'QUEUED': 1})
        self.assertEqual(summary['status'], 'RUNNING')
        gate.set()
        self.drain(scheduler, identity)
        self.assertEqual(self.store.summary(identity)['counts'], {'SUCCEEDED': 3})

    def test_project_library_resolves_project_archive_name_and_hides_group_children(self):
        from genie3d_api import project_library
        group = self.store.create('Warhammer Collection', 'prompts', SETTINGS, 'tandem', 1, False)
        identity = group['id']
        child_dir = self.store.folder(identity) / 'items' / 'item-1' / 'attempt-0001'
        child_dir.mkdir(parents=True)
        child_archive = child_dir / 'project.genie3d'
        ProjectService.save_project(str(child_archive), {'name': 'Warhammer Soldier #1'})
        standalone = self.root / 'project.genie3d'
        ProjectService.save_project(str(standalone), {'name': 'Standalone Named Project'})

        self.assertEqual(project_library.item(child_archive)['name'], 'Warhammer Soldier #1')
        self.assertEqual(project_library.item(standalone)['name'], 'Standalone Named Project')

        app = FastAPI(); app.include_router(project_library.router)
        client = TestClient(app)
        manager = self.scheduler()
        with patch('genie3d_api.batch_scheduler.get_manager', return_value=manager):
            listed = client.post('/project/library/list', data={
                'folder': str(self.root),
                'known_paths': json.dumps([str(child_archive)]),
            })
        self.assertEqual(listed.status_code, 200, listed.text)
        projects = listed.json()['projects']
        names = [entry['name'] for entry in projects]
        self.assertIn('Standalone Named Project', names)
        self.assertIn('Warhammer Collection', names)
        self.assertNotIn('project', names)
        self.assertNotIn('Warhammer Soldier #1', names)

    def test_smart_group_naming_folder_metadata_thumbnail_and_rename_delete(self):
        from genie3d_api import project_library
        app = FastAPI(); app.include_router(router); app.include_router(project_library.router)
        client = TestClient(app)
        manager = self.scheduler()
        with patch('genie3d_api.batch_routes.get_manager', return_value=manager), \
             patch('genie3d_api.batch_scheduler.get_manager', return_value=manager):
            # 1. Generic or empty prompt group name derives clean subject name.
            resp = client.post('/batches', json={
                'name': 'Batch project', 'input_kind': 'prompts',
                'prompts': [{'prompt': 'warhammer soldier — cracked black plate helmet, welded slag mesh', 'count': 3}],
            })
            self.assertEqual(resp.status_code, 200, resp.text)
            prompt_group = resp.json()
            self.assertEqual(prompt_group['name'], 'Warhammer soldier')
            self.assertEqual(prompt_group['directory'], str(self.store.folder(prompt_group['id'])))

            # 2. Generic image group name updates from first uploaded image stem.
            img_resp = client.post('/batches', json={'name': '', 'input_kind': 'images'})
            self.assertEqual(img_resp.status_code, 200, img_resp.text)
            img_id = img_resp.json()['id']
            png_buf = io.BytesIO(); Image.new('RGBA', (40, 40), (220, 80, 40, 255)).save(png_buf, format='PNG')
            up = client.post(f'/batches/{img_id}/images', files={'image': ('vintage_brass_compass.png', png_buf.getvalue(), 'image/png')})
            self.assertEqual(up.status_code, 200, up.text)
            self.assertEqual(client.get(f'/batches/{img_id}?offset=0&limit=200').json()['name'], 'Vintage brass compass')

            # 3. Existing saved generic "Batch project" group derives display name, item_count, group_id, and real thumbnail.
            legacy = self.store.create('Batch project', 'prompts', SETTINGS, 'tandem', 1, False)
            legacy_id = legacy['id']
            self.store.add_prompts(legacy_id, [('Panda with a hat. Panda with a hat. stylized clay 3D render', 2)])
            first_item = self.store.page(legacy_id)[0]
            preview_dir = self.store.folder(legacy_id) / 'items' / first_item['id'] / 'attempt-0001'
            preview_dir.mkdir(parents=True)
            Image.new('RGBA', (64, 64), (30, 140, 220, 255)).save(preview_dir / 'preview.png')
            self.store.update_item(legacy_id, first_item['id'], attempt=1,
                                   result={'phase': 'concepts', 'preview': f'items/{first_item["id"]}/attempt-0001/preview.png'})

            listed = client.post('/project/library/list', data={'folder': str(self.root), 'known_paths': '[]'})
            self.assertEqual(listed.status_code, 200, listed.text)
            by_gid = {p['group_id']: p for p in listed.json()['projects'] if p.get('kind') == 'group'}
            self.assertIn(legacy_id, by_gid)
            legacy_entry = by_gid[legacy_id]
            self.assertEqual(legacy_entry['name'], 'Panda with a hat')
            self.assertEqual(legacy_entry['groupId'], legacy_id)
            self.assertEqual(legacy_entry['group_id'], legacy_id)
            self.assertEqual(legacy_entry['item_count'], 2)
            self.assertIn('thumbnail_url', legacy_entry)
            self.assertIn('thumbnailUrl', legacy_entry)

            thumb = client.get('/project/library/thumbnail', params={'path': legacy_entry['path']})
            self.assertEqual(thumb.status_code, 200, thumb.text)
            self.assertEqual(thumb.headers['content-type'], 'image/png')
            with Image.open(io.BytesIO(thumb.content)) as decoded:
                self.assertEqual(decoded.size, (64, 64))

            # 4. Rename & delete group folder via project_library routes.
            renamed = client.post('/project/library/rename', data={'path': legacy_entry['path'], 'name': 'Cute Pandas'})
            self.assertEqual(renamed.status_code, 200, renamed.text)
            self.assertEqual(renamed.json()['name'], 'Cute Pandas')
            self.assertEqual(self.store.metadata(legacy_id)['name'], 'Cute Pandas')

            deleted = client.post('/project/library/delete', data={'path': legacy_entry['path']})
            self.assertEqual(deleted.status_code, 200, deleted.text)
            self.assertEqual(deleted.json()['status'], 'deleted')
            self.assertTrue(Path(deleted.json()['trash_path']).is_dir())
            self.assertFalse((self.store.root / legacy_id).exists())


if __name__ == '__main__':
    unittest.main()
