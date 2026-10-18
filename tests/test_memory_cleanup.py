"""Exercise actual cleanup handler without loading GPU models or trimming test RAM."""
import ast
import asyncio
import os
import sys
import unittest
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient


class MemoryCleanupTests(unittest.TestCase):
    def run_cleanup(self, available=True, route_busy=False, fail=False):
        runner = SimpleNamespace(acquire_hardware_lock=Mock(return_value=available),
                                 release_hardware_lock=Mock(), release_generation_models=Mock())
        orchestrator = SimpleNamespace(purge_gpu_memory=Mock(side_effect=RuntimeError('unload failed') if fail else None))
        tree = ast.parse(Path('genie3d_api/server.py').read_text(encoding='utf-8'))
        handler = next(node for node in tree.body if isinstance(node, ast.AsyncFunctionDef) and node.name == 'clean_idle_memory')
        app = FastAPI()
        namespace = dict(app=app, HTTPException=HTTPException, uuid=uuid, os=SimpleNamespace(name='test'),
                         gpu_lifecycle_lock=SimpleNamespace(locked=lambda: route_busy), _generate_route_lock=asyncio.Lock())
        exec(compile(ast.Module(body=[handler], type_ignores=[]), 'server.py', 'exec'), namespace)
        with patch.dict(sys.modules, {'genie3d_api.gen_runner': runner,
                                     'genie3d_api.orchestrator': SimpleNamespace(get_orchestrator=lambda: orchestrator)}), \
             patch('genie3d_api.gen_runner', runner, create=True):
            response = TestClient(app, raise_server_exceptions=False).post('/memory/clean')
        return response, runner, orchestrator

    def test_busy_cleanup_cannot_unload_models_or_release_another_owner(self):
        for available, route_busy in ((False, False), (True, True)):
            response, runner, orchestrator = self.run_cleanup(available, route_busy)
            self.assertEqual(response.status_code, 409)
            orchestrator.purge_gpu_memory.assert_not_called()
            runner.release_generation_models.assert_not_called()
            runner.release_hardware_lock.assert_not_called()

    def test_idle_cleanup_releases_its_own_reservation(self):
        response, runner, orchestrator = self.run_cleanup()
        self.assertEqual(response.status_code, 200, response.text)
        orchestrator.purge_gpu_memory.assert_called_once()
        runner.release_generation_models.assert_not_called()
        runner.release_hardware_lock.assert_called_once_with(runner.acquire_hardware_lock.call_args.args[0])
        self.assertGreaterEqual(response.json()['released_bytes'], 0)

    def test_failure_still_releases_its_reservation(self):
        response, runner, _ = self.run_cleanup(fail=True)
        self.assertEqual(response.status_code, 500)
        runner.release_hardware_lock.assert_called_once_with(runner.acquire_hardware_lock.call_args.args[0])


if __name__ == '__main__':
    unittest.main()
