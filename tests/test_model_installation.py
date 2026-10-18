import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

spec=importlib.util.spec_from_file_location('installation',Path(__file__).resolve().parents[1]/'genie3d_api/orchestrator/installation.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class InstallationTests(unittest.TestCase):
    def test_config_only_and_partial_downloads_are_not_installed(self):
        with TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
            root=Path(tmp); model=root/'candidate'; model.mkdir()
            manifest={'model':{'id':'candidate'},'installation':{'required_files':['config.json','*.safetensors']}}
            (model/'config.json').write_text('{}')
            (model/'model.safetensors.incomplete').write_bytes(b'partial')
            self.assertFalse(module.inspect_installation(manifest,root)['installed'])
            (model/'model.safetensors').write_bytes(b'weights')
            result=module.inspect_installation(manifest,root)
            self.assertTrue(result['installed'])
            self.assertEqual(result['state'],'DOWNLOADED')
    def test_all_index_shards_required(self):
        with TemporaryDirectory(dir=Path(__file__).resolve().parent) as tmp:
            root=Path(tmp); model=root/'candidate'; model.mkdir()
            manifest={'model':{'id':'candidate'},'installation':{'required_files':['*.safetensors']}}
            (model/'one.safetensors').write_bytes(b'weights')
            (model/'model.index.json').write_text('{"weight_map":{"a":"one.safetensors","b":"two.safetensors"}}')
            self.assertFalse(module.inspect_installation(manifest,root)['installed'])
            (model/'two.safetensors').write_bytes(b'weights')
            self.assertTrue(module.inspect_installation(manifest,root)['installed'])
    def test_undefined_requirements_never_claim_success(self):
        self.assertFalse(module.inspect_installation({'model':{'id':'test'}})['installed'])
    def test_escaping_model_paths_rejected(self):
        for name in ('../other','a/b','a\\b'):
            with self.assertRaises(ValueError): module.inspect_installation({'model':{'id':name}})

if __name__=='__main__': unittest.main()
