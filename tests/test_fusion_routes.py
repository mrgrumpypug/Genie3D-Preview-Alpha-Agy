"""HTTP reconstruction contract tests without loading models."""
import io
import sys
import unittest
import tempfile
import uuid
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fastapi.testclient import TestClient
from genie3d_api.server import app


class FusionRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        buffer = io.BytesIO()
        Image.new('RGBA', (20, 16), (80, 90, 100, 255)).save(buffer, format='PNG')
        self.files = [('images', ('a.png', buffer.getvalue(), 'image/png')),
                      ('images', ('b.png', buffer.getvalue(), 'image/png'))]

    def test_unsupported_backend_and_options_are_rejected(self):
        for data in ({'model_id': 'vggt-omega'}, {'mesh_upscale': 'true'}, {'bas_relief': 'true'}):
            response = self.client.post('/reconstruct', data=data, files=self.files)
            self.assertEqual(response.status_code, 422, response.text)

    def test_invalid_per_image_profiles_rejected_before_submit(self):
        for value in ('{}', '[{}]', '[{"steps":true,"guidance":6},{"steps":40,"guidance":6}]',
                      '[{"steps":40,"guidance":11},{"steps":40,"guidance":6}]', 'bad json'):
            with patch('genie3d_api.gen_runner.submit_job') as submit:
                response = self.client.post('/reconstruct', data={'image_settings': value}, files=self.files)
                self.assertEqual(response.status_code, 422, response.text)
                submit.assert_not_called()

    def test_reconstruction_id_cannot_escape_storage(self):
        response = self.client.get('/reconstruction/not-an-id')
        self.assertEqual(response.status_code, 422)

    def test_candidate_action_is_validated_and_reaches_cached_job(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            identity=str(uuid.uuid4())
            folder=root/f'{identity}.reconstruction'
            folder.mkdir()
            (folder/'state.json').write_text(json.dumps(dict(priors=[dict(source_id='a',transform=[[1]])],
                sources=[dict(image='source.png')], settings={})))
            with patch('genie3d_api.server.OUTPUT_DIR',str(root)), \
                 patch('genie3d_api.orchestrator.get_orchestrator',return_value=SimpleNamespace(is_busy=lambda:False)), \
                 patch('genie3d_api.gen_runner.submit_job') as submit:
                response=self.client.post(f'/reconstruction/{identity}/fuse',data={'preferred_source_id':'a','action':'use_candidate'})
                self.assertEqual(response.status_code,200,response.text)
                self.assertEqual(submit.call_args.kwargs['cached_fusion_action'],'use_candidate')
                submit.reset_mock()
                response=self.client.post(f'/reconstruction/{identity}/fuse',data={'preferred_source_id':'a','action':'wrong'})
                self.assertEqual(response.status_code,422,response.text)
                submit.assert_not_called()

    def test_only_identified_proposal_asset_can_be_inspected(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            identity=str(uuid.uuid4())
            folder=root/f'{identity}.reconstruction'
            folder.mkdir()
            state=dict(sources=[],priors=[],regional_fusion={})
            (folder/'regional-proposal.glb').write_bytes(b'fixture')
            with patch('genie3d_api.server.OUTPUT_DIR',str(root)):
                (folder/'state.json').write_text(json.dumps(state))
                self.assertEqual(self.client.get(f'/reconstruction/{identity}/asset/regional-proposal.glb').status_code,404)
                state['regional_fusion']['proposal_asset']='regional-proposal.glb'
                (folder/'state.json').write_text(json.dumps(state))
                self.assertEqual(self.client.get(f'/reconstruction/{identity}/asset/regional-proposal.glb').status_code,200)
                self.assertEqual(self.client.get(f'/reconstruction/{identity}/asset/state.json').status_code,404)

    def test_missing_shape_dependencies_fail_before_job(self):
        # The route checks missing files inside an existing configured directory.
        # Always intercept submit so a failed assertion cannot launch real models.
        with tempfile.TemporaryDirectory() as directory, \
             patch('genie3d_api.orchestrator.installation.inspect_installation', return_value={'installed': True}), \
             patch('genie3d_api.gen_runner.WEIGHTS_PATH', directory), \
             patch('genie3d_api.gen_runner.submit_job') as submit:
            response = self.client.post('/reconstruct', files=self.files)
            submit.assert_not_called()
        self.assertEqual(response.status_code, 409)
        self.assertIn('Hunyuan', response.json()['detail'])

    def test_single_image_cadfit_and_default_reach_job(self):
        from genie3d_api import server
        with patch('genie3d_api.gen_runner.is_busy', return_value=False), \
             patch('genie3d_api.segmentation.purge_all_segmentation_vram'), \
             patch('genie3d_api.gen_runner.submit_job', return_value=SimpleNamespace()) as submit:
            for data, expected in (({'cadfit': 'true'}, True), ({}, False)):
                response = self.client.post('/generate', data={'prompt': 'test fixture', **data})
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(submit.call_args.kwargs['cadfit'], expected)
                server._active_jobs.pop(response.json()['job_id'], None)

    def _photo_route(self, fusion25=False, semantic_materials=False, surface_finish=False):
        profiles = [dict(steps=25, guidance=5), dict(steps=60, guidance=7)]
        from genie3d_api import server
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shape = root/'tencent/Hunyuan3D-2.1/hunyuan3d-dit-v2-1'
            shape.mkdir(parents=True)
            for name in ('config.yaml', 'model.fp16.safetensors'):
                (shape/name).write_bytes(b'fixture')
            previous = str(uuid.uuid4())
            old_state = root/f'{previous}.reconstruction/state.json'
            old_state.parent.mkdir()
            old_state.write_text(json.dumps({'schema_version': 1}))
            image = io.BytesIO()
            Image.new('RGB', (1800, 900), 'blue').save(image, format='PNG')
            uploads = self.files + [('source_images', (name, image.getvalue(), 'image/png')) for name in ('source-a.png', 'source-b.png')]
            with patch('genie3d_api.orchestrator.installation.inspect_installation', return_value={'installed': True}), \
                 patch('genie3d_api.orchestrator.preflight.check_memory_availability', return_value={'status': 'Supported'}), \
                 patch('genie3d_api.orchestrator.get_orchestrator', return_value=SimpleNamespace(is_busy=lambda: False)), \
                 patch('genie3d_api.segmentation.purge_all_segmentation_vram'), \
                 patch('genie3d_api.gen_runner.is_busy', return_value=False), \
                 patch('genie3d_api.gen_runner.WEIGHTS_PATH', str(root)), \
                 patch('genie3d_api.fusion_capabilities.texture_requirements', return_value=[]), \
                 patch('genie3d_api.surfaces.finish.require_runtime',return_value={}), \
                 patch('genie3d_api.server.OUTPUT_DIR', str(root)), \
                 patch('genie3d_api.server.require_material_backends') as require_materials, \
                 patch('genie3d_api.gen_runner.submit_job', return_value=SimpleNamespace()) as submit:
                response = self.client.post('/reconstruct', files=uploads,
                    data={'model_id': 'genie-fusion', 'seed': '73', 'generate_texture': 'true', 'cadfit': str(not surface_finish).lower(), 'surface_finish':str(surface_finish).lower(), 'surface_finish_options':json.dumps({'version':1,'strength':.6,'detail':.9}), 'reconstruction_id': previous, 'fusion25': str(fusion25).lower(), 'image_settings': json.dumps(profiles), 'semantic_materials': str(semantic_materials).lower()})
            self.assertEqual(response.status_code, 200, response.text)
            body = response.json()
            self.assertNotEqual(body['reconstruction_id'], previous)
            self.assertEqual(body['pipeline'], 'fusion-2.5-surface-transfer-v1' if fusion25 else 'fusion-evidence-v1')
            values = submit.call_args.kwargs
            self.assertEqual(values['fusion25'], fusion25)
            self.assertEqual(values['semantic_materials'], semantic_materials)
            require_materials.assert_called_once_with(False, semantic_materials)
            self.assertEqual(values['image_settings'], profiles)
            self.assertTrue(values['generate_texture'])
            self.assertEqual(values['cadfit'],not surface_finish)
            self.assertEqual(values['surface_finish'],surface_finish)
            self.assertEqual(values['surface_finish_options'],{'version':1,'strength':.6,'detail':.9})
            self.assertEqual(values['seed'], 73)
            self.assertEqual(values['previous_reconstruction_state'], str(old_state))
            with Image.open(values['photo_paths'][0]) as restored:
                self.assertEqual(restored.size, (1800, 900))
            server._active_jobs.pop(body['job_id'], None)

    def test_texture_seed_previous_version_and_source_resolution_reach_job(self):
        self._photo_route()

    def test_fusion25_opt_in_reaches_job(self):
        self._photo_route(fusion25=True)

    def test_fusion_semantic_materials_reach_admission_and_job(self):
        self._photo_route(fusion25=True, semantic_materials=True)

    def test_surface_finish_reaches_fusion_job(self):
        self._photo_route(fusion25=True,surface_finish=True)

    def test_surface_finish_reaches_single_job_and_mutual_flags_never_submit(self):
        from genie3d_api import server
        with patch('genie3d_api.gen_runner.is_busy',return_value=False), \
             patch('genie3d_api.segmentation.purge_all_segmentation_vram'), \
             patch('genie3d_api.surfaces.finish.require_runtime',return_value={}), \
             patch('genie3d_api.gen_runner.submit_job',return_value=SimpleNamespace()) as submit:
            response=self.client.post('/generate',data={'prompt':'surface fixture','surface_finish':'true',
                'surface_finish_options':json.dumps({'strength':.6,'detail':.9})})
            self.assertEqual(response.status_code,200,response.text)
            self.assertTrue(submit.call_args.kwargs['surface_finish'])
            self.assertEqual(submit.call_args.kwargs['surface_finish_options'],{'version':1,'strength':.6,'detail':.9})
            server._active_jobs.pop(response.json()['job_id'],None)
            submit.reset_mock()
            for endpoint,arguments in [('/generate',{'data':{'prompt':'surface fixture','cadfit':'true','surface_finish':'true'}}),
                ('/reconstruct',{'files':self.files,'data':{'cadfit':'true','surface_finish':'true'}})]:
                invalid=self.client.post(endpoint,**arguments)
                self.assertEqual(invalid.status_code,422,invalid.text)
                submit.assert_not_called()


if __name__ == '__main__':
    unittest.main()
