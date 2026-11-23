import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from genie3d_api import model_downloads as module


def manifest(model_id='candidate'):
    return {'model': {'id': model_id, 'adapter_id': 'flux2-klein'},
            'installation': {'repository': 'example/model', 'revision': 'fixed-revision',
                             'allow_patterns': ['*.json', '*.safetensors'],
                             'required_files': ['config.json', '*.safetensors']}}


def settled(service, model_id='candidate'):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        result = service.status(model_id)
        if result['state'] != 'downloading':
            return result
        time.sleep(.005)
    raise AssertionError('Installer did not finish')


class DownloadTests(unittest.TestCase):
    def test_download_verifies_all_shards_and_resume_preserves_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            calls = []
            def snapshot(**args):
                calls.append(args)
                target = Path(args['local_dir'])
                (target / 'config.json').write_text('{}')
                (target / 'model.safetensors').write_bytes(b'complete shard')
                (target / 'model.index.json').write_text('{"weight_map":{"a":"model.safetensors","b":"second.safetensors"}}')
            with self.assertRaisesRegex(module.InstallationError, 'second.safetensors'):
                module.install_model(manifest(), root, snapshot=snapshot)
            (root / 'candidate' / 'second.safetensors').write_bytes(b'resumed shard')
            self.assertTrue(module.install_model(manifest(), root, snapshot=snapshot)['installed'])
            self.assertEqual(calls[0]['revision'], 'fixed-revision')
            self.assertEqual(calls[0]['allow_patterns'], ['*.json', '*.safetensors'])
            self.assertEqual((root / 'candidate' / 'second.safetensors').read_bytes(), b'resumed shard')

    def test_unsupported_mage_does_not_create_files_or_download(self):
        candidate = manifest('mage-flow-turbo')
        candidate['model']['adapter_id'] = 'mage-flow'
        with TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'no supported runtime'):
                module.install_model(candidate, Path(tmp), snapshot=lambda **_: self.fail('No network allowed'))
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_extra_component_and_9b_config_are_verified(self):
        candidate = manifest('flux2-klein-9b')
        candidate['installation']['required_files'] = ['config.json', '*.gguf', 'text_encoder/*.safetensors']
        candidate['installation']['extras'] = [{'repository': 'example/encoder', 'subdirectory': 'text_encoder'}]
        with TemporaryDirectory() as tmp:
            def snapshot(**args):
                target = Path(args['local_dir'])
                target.mkdir(parents=True, exist_ok=True)
                (target / ('encoder.safetensors' if target.name == 'text_encoder' else 'model.gguf')).write_bytes(b'fixture')
            self.assertTrue(module.install_model(candidate, Path(tmp), snapshot=snapshot)['installed'])

    def test_duplicate_is_idempotent_other_model_conflicts_and_failure_retries(self):
        release, entered = threading.Event(), threading.Event()
        calls = []
        def install(candidate, report):
            calls.append(candidate)
            entered.set()
            release.wait(3)
            raise OSError('private signed URL must not appear')
        service = module.ModelDownloads(install)
        try:
            service.start(manifest())
            self.assertTrue(entered.wait(2))
            self.assertEqual(service.start(manifest())['state'], 'downloading')
            with self.assertRaises(RuntimeError):
                service.start(manifest('another'))
        finally:
            release.set()
        result = settled(service)
        self.assertEqual(result['state'], 'failed')
        self.assertNotIn('private signed URL', result['message'])
        self.assertEqual(len(calls), 1)
        service.installer = lambda candidate, report: None
        service.start(manifest())
        self.assertEqual(settled(service)['state'], 'complete')

    def test_missing_shared_components_block_installation_and_are_downloaded(self):
        candidate = manifest()
        candidate['installation']['shared_components'] = [
            {'model': 'shared', 'required_files': ['vae/weights.safetensors'], 'allow_patterns': ['vae/*']}]
        source = manifest('shared')
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / 'candidate'
            target.mkdir()
            (target / 'config.json').write_text('{}')
            (target / 'model.safetensors').write_bytes(b'own')
            self.assertFalse(module.inspect_installation(candidate, root)['installed'])
            calls = []
            def snapshot(**args):
                calls.append(args)
                if Path(args['local_dir']).name == 'shared':
                    shared = Path(args['local_dir']) / 'vae'
                    shared.mkdir(parents=True)
                    (shared / 'weights.safetensors').write_bytes(b'fixture')
            with patch.object(module, 'get_manifest', return_value=source):
                self.assertTrue(module.install_model(candidate, root, snapshot=snapshot)['installed'])
            self.assertEqual(calls[-1]['allow_patterns'], ['vae/*'])

    def test_api_unknown_unsupported_and_complete(self):
        app = FastAPI()
        app.include_router(module.router)
        service = module.ModelDownloads(lambda candidate, report: None)
        blocked = manifest('mage')
        blocked['model']['adapter_id'] = 'mage-flow'
        with patch.object(module, 'downloads', service), patch.object(module, 'get_manifest', side_effect=lambda name: {'candidate': manifest(), 'mage': blocked}.get(name)):
            with TestClient(app) as client:
                self.assertEqual(client.post('/models/unknown/installation').status_code, 404)
                response = client.post('/models/mage/installation')
                self.assertEqual(response.status_code, 409)
                self.assertIn('no supported runtime', response.json()['detail'])
                self.assertEqual(client.post('/models/candidate/installation').status_code, 202)
                self.assertEqual(settled(service)['state'], 'complete')
                self.assertEqual(client.get('/models/candidate/installation').json()['state'], 'complete')
