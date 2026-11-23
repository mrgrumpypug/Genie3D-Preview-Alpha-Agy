"""Focused checks for RAM settling after large in-process model unloads."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from genie3d_api.orchestrator import preflight


class ReferenceMemoryPreflightTests(unittest.TestCase):
    manifest = {"hardware_profile": {"minimum_ram_mb": 4096}}

    def test_low_reported_ram_cannot_override_gpu_support(self):
        manifest = {'hardware_profile': {'minimum_ram_mb': 4000, 'estimated_vram_mb': 5500}}
        snapshot = dict(device_name='RTX4060', vram_total_mb=8192, vram_free_mb=8192,
                        ram_total_mb=16384, ram_free_mb=1200)
        self.assertEqual(preflight.check_memory_availability(manifest, snapshot)['status'], 'Comfortable')
        snapshot['ram_free_mb'] = 4000
        self.assertEqual(preflight.check_memory_availability(manifest, snapshot)['status'], 'Comfortable')

    def test_compatibility_entry_never_waits_for_reported_ram(self):
        low = {"status": "Unsupported", "free_ram_mb": 1024}
        ready = {"status": "Tight", "free_ram_mb": 8192}
        with patch.object(preflight, "check_memory_availability", side_effect=[low, ready]) as check, \
             patch.object(preflight.time, "monotonic", side_effect=[0.0, 0.0, 0.0]), \
             patch.object(preflight.time, "sleep") as sleep:
            result = preflight.wait_for_memory_availability(self.manifest)
        self.assertEqual(result, low)
        check.assert_called_once_with(self.manifest)
        sleep.assert_not_called()

    def test_explicitly_unavailable_model_is_not_retried(self):
        manifest = {
            "hardware_profile": {"minimum_ram_mb": 4096},
            "availability": {"state": "UNAVAILABLE"},
        }
        unavailable = {"status": "Unsupported", "free_ram_mb": 1024}
        with patch.object(preflight, "check_memory_availability", return_value=unavailable) as check, \
             patch.object(preflight.time, "sleep") as sleep:
            result = preflight.wait_for_memory_availability(manifest)
        self.assertEqual(result, unavailable)
        check.assert_called_once_with(manifest)
        sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
