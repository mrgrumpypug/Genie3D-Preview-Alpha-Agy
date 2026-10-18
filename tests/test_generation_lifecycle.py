"""Focused regressions for the shared 2D/3D hardware reservation."""
import sys
import unittest
from unittest.mock import Mock, patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from genie3d_api.orchestrator.model_orchestrator import ModelOrchestrator


class HardwareReservationTests(unittest.TestCase):
    def test_reference_generation_releases_its_mesh_runner_reservation(self):
        orchestrator = ModelOrchestrator()
        with patch("genie3d_api.gen_runner.acquire_hardware_lock", return_value=True) as acquire, \
             patch("genie3d_api.gen_runner.release_hardware_lock") as release:
            with orchestrator._hardware_reservation():
                pass
        owner = acquire.call_args.args[0]
        self.assertTrue(owner.startswith("reference-"))
        release.assert_called_once_with(owner)

    def test_reference_generation_fails_before_loading_when_mesh_is_running(self):
        orchestrator = ModelOrchestrator()
        with patch("genie3d_api.gen_runner.acquire_hardware_lock", return_value=False), \
             patch("genie3d_api.gen_runner.release_hardware_lock") as release:
            with self.assertRaisesRegex(RuntimeError, "still running"):
                with orchestrator._hardware_reservation():
                    pass
        release.assert_not_called()

    def test_reference_entrypoint_holds_reservation_even_when_validation_fails(self):
        orchestrator = ModelOrchestrator()
        with patch("genie3d_api.gen_runner.acquire_hardware_lock", return_value=True) as acquire, \
             patch("genie3d_api.gen_runner.release_hardware_lock") as release:
            with self.assertRaisesRegex(ValueError, "Unknown model"):
                orchestrator.generate_reference_image(
                    "test object",
                    model_id="missing-test-model",
                    enable_view_optimizer=False,
                )
        owner = acquire.call_args.args[0]
        release.assert_called_once_with(owner)

    def test_orchestrator_cleanup_drops_mesh_owners_without_recursive_entrypoint(self):
        orchestrator = ModelOrchestrator()
        adapter = Mock()
        orchestrator._active_adapter = adapter
        orchestrator._active_model_id = "flux2-klein-4b"
        with patch("genie3d_api.gen_runner.release_mesh_model_owners") as release_mesh, \
             patch("genie3d_api.segmentation.purge_all_segmentation_vram") as release_segmentation:
            orchestrator.purge_gpu_memory()
        adapter.purge.assert_called_once()
        release_mesh.assert_called_once()
        release_segmentation.assert_called_once_with(force_all=True)
        self.assertIsNone(orchestrator._active_adapter)

    def test_runner_cleanup_delegates_to_one_orchestrator_pass(self):
        from genie3d_api import gen_runner
        orchestrator = Mock()
        with patch("genie3d_api.orchestrator.get_orchestrator", return_value=orchestrator), \
             patch.object(gen_runner, "release_mesh_model_owners") as release_mesh:
            gen_runner.release_generation_models()
        orchestrator.purge_gpu_memory.assert_called_once()
        release_mesh.assert_not_called()


if __name__ == "__main__":
    unittest.main()
