"""Real progress contract and extracted production handlers, without model loads."""
import ast
import asyncio
import io
import sys
import types
import unittest
import uuid
from pathlib import Path
from typing import Any, Dict, Optional
from unittest.mock import patch

from genie3d_api import reference_progress as progress

ROOT = Path(__file__).resolve().parents[1]


class ProgressTests(unittest.IsolatedAsyncioTestCase):
    async def test_thread_context_isolation_and_monotonic_retries(self):
        async def run(key, steps):
            with progress.track(key):
                await asyncio.to_thread(progress.report, 'generating', steps, 4)
                before = progress.snapshot(key)['percent']
                progress.report('preparing')
                self.assertEqual(progress.snapshot(key)['percent'], before)
                return before
        a, b = str(uuid.uuid4()), str(uuid.uuid4())
        self.assertEqual(await asyncio.gather(run(a, 1), run(b, 3)), [40, 70])
        progress.report('ready')  # outside a tracked request must do nothing
        self.assertEqual(progress.snapshot(a)['percent'], 40)

    async def test_failure_and_success_never_report_100(self):
        key = str(uuid.uuid4())
        with self.assertRaises(RuntimeError), progress.track(key):
            progress.report('generating', 2, 4)
            raise RuntimeError('simulated failure')
        self.assertEqual(progress.snapshot(key)['percent'], 55)
        self.assertTrue(progress.snapshot(key)['done'])
        with self.assertRaises(ValueError), progress.track(key):
            pass
        key = str(uuid.uuid4())
        with progress.track(key):
            progress.report('ready')
        self.assertEqual(progress.snapshot(key)['percent'], 99)

    async def test_registry_bounded_and_expired_records_unavailable(self):
        for _ in range(70):
            with progress.track(str(uuid.uuid4())):
                progress.report('ready')
        self.assertLessEqual(len(progress._records), 64)
        key = str(uuid.uuid4())
        with progress.track(key):
            progress.report('ready')
        with patch.object(progress, 'monotonic', return_value=progress.monotonic() + 601):
            self.assertIsNone(progress.snapshot(key))

    async def test_actual_diffusers_callback_counts_real_timesteps_without_tensors(self):
        tree = ast.parse((ROOT / 'genie3d_api/orchestrator/diffusers_adapter.py').read_text())
        cls = next(node for node in tree.body if isinstance(node, ast.ClassDef))
        method = next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == 'generate')
        states = types.SimpleNamespace(READY='ready', GENERATING='generating', FAILED='failed')
        ns = dict(Dict=Dict, Any=Any, torch=None, RuntimeState=states, io=io, report_reference_progress=progress.report)
        exec(compile(ast.Module(body=[method], type_ignores=[]), '<actual adapter>', 'exec'), ns)
        key = str(uuid.uuid4())
        observed = []
        class Pipeline:
            num_timesteps = 6  # scheduler's actual count wins over requested 4
            def __call__(self, **kwargs):
                self_outer.assertEqual(kwargs['callback_on_step_end_tensor_inputs'], [])
                callback_data = {}
                for index in range(6):
                    result = kwargs['callback_on_step_end'](self, index, None, callback_data)
                    self_outer.assertIs(result, callback_data)
                    observed.append(progress.snapshot(key)['percent'])
                image = types.SimpleNamespace(mode='RGB', save=lambda buf, **_: buf.write(b'png'))
                return types.SimpleNamespace(images=[image])
        self_outer = self
        adapter = types.SimpleNamespace(state='ready', pipeline=Pipeline())
        adapter._set_state = lambda value, *args: setattr(adapter, 'state', value)
        with progress.track(key):
            result = ns['generate'](adapter, {'prompt': 'fixture', 'steps': 4})
        self.assertEqual(result, b'png')
        self.assertEqual(observed, [35, 45, 55, 65, 75, 85])
        self.assertEqual(progress.snapshot(key)['stage'], 'Decoding image')
        self.assertEqual(adapter.state, 'ready')


class RouteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from fastapi import FastAPI, Form, HTTPException
        from fastapi.responses import JSONResponse
        import httpx
        app = FastAPI()
        source = ast.parse((ROOT / 'genie3d_api/server.py').read_text(encoding='utf-8'))
        functions = [node for node in source.body if isinstance(node, ast.AsyncFunctionDef)
                     and node.name in ('text2image', 'text2image_progress')]
        ns = dict(app=app, Form=Form, HTTPException=HTTPException, JSONResponse=JSONResponse,
                  Optional=Optional, asyncio=asyncio, sys=sys, gpu_lifecycle_lock=asyncio.Lock())
        exec(compile(ast.Module(body=functions, type_ignores=[]), '<actual routes>', 'exec'), ns)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://fixture')

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_progress_visible_during_post_and_legacy_response_retained(self):
        import threading
        import genie3d_api
        from enum import Enum
        entered, release = threading.Event(), threading.Event()
        key = str(uuid.uuid4())
        def generate(*args, **kwargs):
            progress.report('generating', 2, 4)
            entered.set()
            if not release.wait(5):
                raise RuntimeError('fixture timed out')
            return (b'png', 123)
        fake_runner = types.SimpleNamespace(is_busy=lambda: False)
        modules = {'genie3d_api.gen_runner': fake_runner,
                   'genie3d_api.concept_generator': types.SimpleNamespace(generate_2d_concept=generate),
                   'genie3d_api.reconstruction_planner.data_model': types.SimpleNamespace(ViewMode=Enum('ViewMode', {'AUTO': 'auto'}))}
        with patch.dict(sys.modules, modules), patch.object(genie3d_api, 'gen_runner', fake_runner, create=True):
            pending = asyncio.create_task(self.client.post('/text2image', data={'prompt': 'fixture', 'progress_id': key}))
            try:
                self.assertTrue(await asyncio.to_thread(entered.wait, 3))
                status = await self.client.get(f'/text2image/progress/{key}')
                self.assertEqual(status.json()['percent'], 55)
                self.assertEqual(status.headers['cache-control'], 'no-store')
                self.assertFalse(pending.done())
            finally:
                release.set()
            response = await pending
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()['image_b64'], 'cG5n')
            self.assertEqual(response.json()['seed'], 123)
            self.assertEqual(progress.snapshot(key)['percent'], 99)
            self.assertTrue(progress.snapshot(key)['done'])
            # Old callers can omit the new optional field.
            legacy = await self.client.post('/text2image', data={'prompt': 'fixture'})
            self.assertEqual(legacy.status_code, 200)

    async def test_missing_and_invalid_ids(self):
        self.assertEqual((await self.client.get('/text2image/progress/unknown')).status_code, 404)
        self.assertEqual((await self.client.post('/text2image', data={'prompt': 'fixture', 'progress_id': 'bad id'})).status_code, 422)


if __name__ == '__main__':
    unittest.main()
