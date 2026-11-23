import sys
import unittest
import threading
from types import SimpleNamespace
from unittest.mock import patch

from genie3d_api.generation_availability import generation_availability
from genie3d_api.hardware_arbiter import HardwareArbiter


class GenerationAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.hardware = HardwareArbiter()
        self.patches = [patch('genie3d_api.hardware_arbiter.arbiter', self.hardware),
                        patch.dict(sys.modules, {'genie3d_api.gen_runner': SimpleNamespace(is_busy=lambda: False),
                            'genie3d_api.orchestrator.model_orchestrator': SimpleNamespace(_global_orchestrator=None),
                            'genie3d_api.batch_scheduler': SimpleNamespace(_manager=None)})]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    def test_idle_and_exclusive_interactive_capability(self):
        with patch('psutil.virtual_memory', side_effect=AssertionError('RAM is not admission')):
            result = generation_availability()
        self.assertTrue(result['available'])
        self.assertFalse(result['simultaneous'])
        self.assertIn('pipeline', result['simultaneous_reason'])

    def test_hardware_lifecycle_submission_and_runner_ownership(self):
        self.hardware.acquire_exclusive('segmentation')
        self.assertFalse(generation_availability()['available'])
        self.hardware.release('segmentation')
        self.assertFalse(generation_availability(lifecycle_busy=True)['available'])
        self.assertFalse(generation_availability(submission_busy=True)['available'])
        sys.modules['genie3d_api.gen_runner'].is_busy = lambda: True
        self.assertFalse(generation_availability()['available'])

    def test_queued_batch_blocks_between_worker_stages(self):
        sys.modules['genie3d_api.batch_scheduler']._manager = SimpleNamespace(has_pending_work=lambda: True)
        self.assertFalse(generation_availability()['available'])
        sys.modules['genie3d_api.batch_scheduler']._manager = SimpleNamespace(has_pending_work=lambda: False)
        self.assertTrue(generation_availability()['available'])


class SchedulingRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        from genie3d_api.server import app
        # No lifespan entry: never boot models or recover/start batch workers.
        cls.client = TestClient(app)

    def test_availability_contract_forwards_ownership_checks(self):
        expected = {'available': False, 'simultaneous': False, 'reason': 'busy'}
        with patch('genie3d_api.generation_availability.generation_availability', return_value=expected) as inspect:
            response = self.client.get('/generation/availability')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)
        self.assertIsInstance(inspect.call_args.kwargs['lifecycle_busy'], bool)
        self.assertIsInstance(inspect.call_args.kwargs['submission_busy'], bool)

    def test_reconnect_identity_distinguishes_missing_running_and_done_jobs(self):
        import genie3d_api
        job = SimpleNamespace(status='RUNNING', done=threading.Event())
        runner = SimpleNamespace(get_job=lambda identity: job if identity == 'known' else None)
        with patch.dict(sys.modules, {'genie3d_api.gen_runner': runner}), patch.object(genie3d_api, 'gen_runner', runner, create=True):
            self.assertEqual(self.client.get('/jobs/missing').status_code, 404)
            self.assertEqual(self.client.get('/jobs/known').json(), {'job_id': 'known', 'status': 'RUNNING', 'done': False})
            job.status = 'COMPLETED'
            job.done.set()
            self.assertTrue(self.client.get('/jobs/known').json()['done'])


if __name__ == '__main__':
    unittest.main()
