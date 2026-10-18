import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from genie3d_api.orchestrator.runtime_registry import inspect_runtime, require_reference_adapter
from genie3d_api.orchestrator.manifest_registry import list_manifests


class RuntimeRegistryTests(unittest.TestCase):
    def test_catalog_runtime_is_separate_from_weights(self):
        catalog = {m['model']['id']: m for m in list_manifests()}
        self.assertTrue(inspect_runtime(catalog['flux2-klein-4b'])['adapter_available'])
        self.assertTrue(inspect_runtime(catalog['da3-base'])['adapter_available'])
        self.assertNotIn('llada-image-turbo', catalog)
        self.assertFalse(inspect_runtime(catalog['mage-flow-turbo'])['adapter_available'])
        with self.assertRaises(ValueError):
            require_reference_adapter(catalog['da3-base'])

    def test_name_does_not_select_a_different_flux_model(self):
        with self.assertRaises(ValueError):
            require_reference_adapter({'model': {'id': 'future-flux-special'}})
        self.assertEqual(require_reference_adapter({'model': {'id': 'custom', 'adapter_id': 'flux2-klein'}}), 'flux2-klein')


if __name__ == '__main__':
    unittest.main()
