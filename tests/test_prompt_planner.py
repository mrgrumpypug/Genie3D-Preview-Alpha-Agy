"""Planner contracts and process ownership; these tests never load real weights."""
import asyncio
import copy
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from genie3d_api import prompt_planner_runtime as runtime
from genie3d_api.prompt_planner import plan_variations, validate_plan
from genie3d_api.prompt_planner_routes import router, _owned_request


def fixture():
    return {'scope': 'variants', 'base_prompt': 'An old tree', 'requirements': ['green'], 'dimensions': [
        {'label': label, 'choices': [f'{label} {value}' for value in ['A', 'B', 'C']]}
        for label in ['Trunk shape', 'Branch layout', 'Canopy shape']]}


class PlannerTests(unittest.TestCase):
    def test_generic_schema_keeps_explicit_requirements_and_checks_capacity(self):
        result = validate_plan(fixture(), 20, '20 green trees')
        self.assertEqual(result['requirements'], ['green'])
        self.assertEqual(result['dimensions'][1]['id'], 'dimension-1')
        with self.assertRaisesRegex(ValueError, 'combinations'):
            validate_plan(fixture(), 28)
        with self.assertRaisesRegex(ValueError, 'not in your request'):
            validate_plan(fixture(), 20, 'old trees')

    def test_deduplicates_subject_and_redundant_requirements_and_prefixes(self):
        plan = {
            'scope': 'variants',
            'base_prompt': 'Panda with a hat. Panda with a hat.',
            'requirements': ['Panda with a hat', 'miniature figurine', 'stylized clay 3D render', 'miniature figurine'],
            'dimensions': [
                {'label': 'Hat style', 'choices': ['Panda with a hat, tall striped top hat.', 'pointed wizard hat', 'woven straw sun hat']},
                {'label': 'Expression', 'choices': ['wide-eyed surprised look', 'cheeky sly grin', 'sleepy gentle smile']},
                {'label': 'Surface finish', 'choices': ['hand-pinched matte clay', 'smooth satin glaze', 'carved fur striations']},
            ],
        }
        source = 'Panda with a hat, miniature figurine, stylized clay 3D render'
        result = validate_plan(plan, 5, source)
        self.assertEqual(result['basePrompt'], 'Panda with a hat')
        self.assertEqual(result['requirements'], ['miniature figurine', 'stylized clay 3D render'])
        self.assertEqual(result['dimensions'][0]['choices'][0], 'tall striped top hat')

    def test_rejects_bare_orphan_colors_and_qualifies_part_labeled_colors(self):
        bare_plan = fixture()
        bare_plan['dimensions'][0] = {'label': 'Color', 'choices': ['yellow', 'brown', 'red', 'blue']}
        with self.assertRaisesRegex(ValueError, 'bare colour'):
            validate_plan(bare_plan, 5, '20 green trees')

        part_plan = fixture()
        part_plan['dimensions'][0] = {'label': 'Hat color', 'choices': ['yellow', 'brown', 'red', 'blue']}
        result = validate_plan(part_plan, 5, '20 green trees')
        self.assertEqual(result['dimensions'][0]['choices'], ['yellow hat', 'brown hat', 'red hat', 'blue hat'])

    def test_rejects_unrequested_measurements_and_2d_outline_terms(self):
        meas_plan = fixture()
        meas_plan['requirements'] = []
        meas_plan['dimensions'][0] = {'label': 'Size', 'choices': ['1 cm tall', '1.5 cm tall', '2.5 cm tall']}
        with self.assertRaisesRegex(ValueError, 'physical measurements'):
            validate_plan(meas_plan, 5, 'Panda with a hat, miniature figurine')
        # Allowed when user explicitly requested cm measurements.
        allowed = validate_plan(meas_plan, 5, 'miniature figurine, 2 cm tall')
        self.assertEqual(allowed['dimensions'][0]['choices'][0], '1 cm tall')

        outline_plan = fixture()
        outline_plan['dimensions'][1] = {'label': 'Texture', 'choices': ['smooth clay surface', 'minimalist outline', 'carved fur lines']}
        with self.assertRaisesRegex(ValueError, '2D illustration'):
            validate_plan(outline_plan, 5, 'green stylized clay panda')
        # Allowed when user explicitly requested outline style.
        allowed_outline = validate_plan(outline_plan, 5, 'green minimalist outline panda')
        self.assertIn('minimalist outline', allowed_outline['dimensions'][1]['choices'])

    def test_corrective_retry_and_salvage_recover_from_bad_first_attempt(self):
        bad = {
            'scope': 'variants',
            'base_prompt': 'Panda with a hat',
            'requirements': ['Panda with a hat', 'miniature figurine'],
            'dimensions': [
                {'label': 'Hat style', 'choices': ['tall top hat', 'pointed wizard hat', 'straw sun hat']},
                {'label': 'Expression', 'choices': ['wide-eyed surprise', 'sly grin', 'peaceful smile']},
                {'label': 'Color', 'choices': ['yellow', 'red', 'blue']},
            ],
        }
        good = copy.deepcopy(bad)
        good['dimensions'][2] = {'label': 'Hat accent', 'choices': ['mustard-yellow hat ribbon', 'crimson wool band', 'cobalt glazed trim']}
        completion = Mock(side_effect=[bad, good])
        result = plan_variations('Panda with a hat, miniature figurine', 5, 10, completion=completion)
        self.assertEqual(completion.call_count, 2)
        self.assertEqual(result['requirements'], ['miniature figurine'])
        self.assertIn('mustard-yellow hat ribbon', result['dimensions'][2]['choices'])

        # If a retry still keeps one bogus measurement dimension alongside 3 valid ones covering count, salvage drops it.
        salvageable = copy.deepcopy(good)
        salvageable['dimensions'].append({'label': 'Height', 'choices': ['1 cm tall', '1.5 cm tall', '2.5 cm tall']})
        completion_salvage = Mock(side_effect=[salvageable, salvageable])
        salvaged = plan_variations('Panda with a hat, miniature figurine', 5, 10, completion=completion_salvage)
        self.assertEqual(len(salvaged['dimensions']), 3)
        self.assertNotIn('Height', [dim['label'] for dim in salvaged['dimensions']])

    def test_invalid_model_output_never_becomes_a_plan(self):
        for mutate in [lambda p: p.update(base_prompt=''), lambda p: p.update(dimensions=[]),
                       lambda p: p['dimensions'][0].update(choices=['Same', 'same', 'Other']),
                       lambda p: p['dimensions'][0].update(choices=['a tall hat.', 'Tall hat', 'Other']),
                       lambda p: p.update(requirements=['x' * 241]),
                       lambda p: p.update(extra='ignored')]:
            plan = fixture(); mutate(plan)
            with self.assertRaises(ValueError):
                validate_plan(plan, 3)

    def test_explicit_collection_wording_constrains_scope_without_subject_catalogs(self):
        value = fixture(); value['scope'] = 'collection'
        completion = Mock(return_value=value)
        plan_variations('green assets for an imaginary environment', 3, 4, completion=completion)
        self.assertEqual(completion.call_args.args[1]['properties']['scope']['enum'], ['collection'])
        completion.return_value['scope'] = 'variants'
        with self.assertRaisesRegex(ValueError, 'collection scope'):
            plan_variations('green assets for an imaginary environment', 3, 4, completion=completion)

    def test_request_passes_source_count_seed_and_local_cancellation(self):
        completion = Mock(return_value=fixture())
        cancel = threading.Event()
        result = plan_variations('20 green trees', 20, 42, cancel, completion=completion)
        self.assertEqual(result['basePrompt'], 'An old tree')
        args, kwargs = completion.call_args
        self.assertIn('20 green trees', args[0][1]['content'])
        self.assertEqual(kwargs['seed'], 42); self.assertIs(kwargs['cancel'], cancel)
        cancel.set()
        with self.assertRaises(runtime.PlannerCancelled):
            plan_variations('green trees', 3, 42, cancel, completion=completion)

    def test_http_validation_and_no_inference_for_status(self):
        app = FastAPI(); app.include_router(router)
        with TestClient(app) as client, patch.object(runtime, 'status', return_value={'ready': True}), patch('genie3d_api.prompt_planner_routes.plan_variations', return_value={'basePrompt': 'test'}) as planner:
            self.assertEqual(client.get('/prompt-planner/status').json(), {'ready': True})
            planner.assert_not_called()
            self.assertEqual(client.post('/prompt-planner/plan', json={'prompt': 'trees', 'count': 0, 'seed': 2}).status_code, 422)
            response = client.post('/prompt-planner/plan', json={'prompt': 'trees', 'count': 20, 'seed': 2})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(planner.call_args.args[:3], ('trees', 20, 2))

    def test_disconnect_cancels_and_joins_the_owned_operation(self):
        request = Mock(); request.receive = AsyncMock(return_value={'type': 'http.disconnect'})
        finished = threading.Event()
        def operation(cancel):
            cancel.wait(2); finished.set()
            raise runtime.PlannerCancelled()
        with self.assertRaises(HTTPException) as caught:
            asyncio.run(_owned_request(request, operation))
        self.assertEqual(caught.exception.status_code, 499); self.assertTrue(finished.is_set())

    def test_local_process_is_cpu_only_and_reaped_after_success_or_error(self):
        for malformed in [False, True]:
            process = Mock(); process.poll.return_value = None
            process.terminate.side_effect = lambda: setattr(process.poll, 'return_value', 0)
            def read(url, **kwargs):
                if url.endswith('/health'): return {'status': 'ok'}
                self.assertTrue(kwargs['token'])
                return {'choices': [{'finish_reason': 'stop', 'message': {'content': 'invalid' if malformed else json.dumps(fixture())}}]}
            with tempfile.TemporaryDirectory() as temp, patch.object(runtime, 'status', return_value={'ready': True}), patch.object(runtime, 'paths', return_value=(Path(temp) / 'model', Path(temp) / 'llama-server.exe')), patch.object(runtime.subprocess, 'Popen', return_value=process) as spawn, patch.object(runtime, '_read_json', side_effect=read), patch('genie3d_api.worker_job.WorkerJob') as job:
                if malformed:
                    with self.assertRaises(ValueError): runtime.complete([], {}, seed=42, cancel=threading.Event(), log_path=Path(temp) / 'run.log')
                else:
                    self.assertEqual(runtime.complete([], {}, seed=42, cancel=threading.Event(), log_path=Path(temp) / 'run.log'), fixture())
                command = spawn.call_args.args[0]
                self.assertEqual(command[command.index('--n-gpu-layers') + 1], '0')
                self.assertEqual(command[command.index('--host') + 1], '127.0.0.1')
                process.terminate.assert_called(); process.wait.assert_called()
                job.return_value.assign.assert_called_once_with(process); job.return_value.close.assert_called_once()
            self.assertTrue(runtime._inference_lock.acquire(blocking=False)); runtime._inference_lock.release()


if __name__ == '__main__': unittest.main()
