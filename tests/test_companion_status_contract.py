import ast
import asyncio
import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

class CompanionStatusContract(unittest.IsolatedAsyncioTestCase):
    async def test_real_status_function_reports_cancellation_without_fabricating_completion(self):
        source = ast.parse((Path(__file__).resolve().parents[1] / 'genie3d_api/server.py').read_text(encoding='utf-8'))
        function = next(node for node in source.body if isinstance(node, ast.AsyncFunctionDef) and node.name == 'status')
        function.decorator_list = []
        done = False
        job = types.SimpleNamespace(logs=[], progress=0.375, status='CANCELLING', error=None, output_path=None)
        job.done = types.SimpleNamespace(is_set=lambda: done)
        async def sleep(_):
            nonlocal done
            job.status = 'CANCELLED'; job.error = 'Generation cancelled'; done = True
        class Response:
            def __init__(self, iterator, **_): self.body_iterator = iterator
        namespace = {'json': json, 'asyncio': types.SimpleNamespace(sleep=sleep), 'StreamingResponse': Response}
        exec(compile(ast.Module(body=[function], type_ignores=[]), '<actual status route>', 'exec'), namespace)
        package = types.ModuleType('genie3d_api')
        package.gen_runner = types.SimpleNamespace(get_job=lambda _: job)
        with patch.dict(sys.modules, {'genie3d_api': package}):
            response = await namespace['status']('actual-id')
            events = [json.loads(event.removeprefix('data: ').strip()) async for event in response.body_iterator]
        self.assertEqual(events[0]['state'], 'CANCELLING')
        self.assertFalse(events[0]['done'])
        self.assertEqual(events[0]['progress'], 0.375)
        self.assertEqual(events[-1]['state'], 'CANCELLED')
        self.assertTrue(events[-1]['done'])
        self.assertEqual(events[-1]['error'], 'Generation cancelled')
        self.assertNotEqual(events[-1]['progress'], 1)

if __name__ == '__main__': unittest.main()
