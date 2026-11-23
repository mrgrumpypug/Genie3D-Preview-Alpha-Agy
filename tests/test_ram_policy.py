"""Cross-path host-RAM policy, independent of a real machine's free memory."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import trimesh

from genie3d_api.hardware_arbiter import HardwareArbiter
from genie3d_api.materials.supermat_runtime import automatic_atlas, resource_plan, wait_for_resources
from genie3d_api.orchestrator.preflight import check_memory_availability
from genie3d_api.surfaces.finish import finish_mesh
from genie3d_api.worker_pressure import MemoryPressure


class RamPolicyTests(unittest.TestCase):
    def test_ram_snapshot_cannot_change_model_availability(self):
        manifest = {'hardware_profile': {'minimum_ram_mb': 16000, 'tested_ram_mb': 24000,
                                        'tested_vram_mb': 6000, 'cpu_offload': 'selective'}}
        for free in (0, 100, 1000, 64000):
            snap = dict(ram_free_mb=free, ram_total_mb=16000, vram_total_mb=8192, vram_free_mb=8192)
            self.assertEqual(check_memory_availability(manifest, snap)['status'], 'Comfortable')
            snap.update(vram_total_mb=0, vram_free_mb=0)
            self.assertEqual(check_memory_availability(manifest, snap)['status'], 'Offloaded')
        manifest['hardware_profile']['cpu_offload'] = 'none'
        snap.update(vram_total_mb=8192, vram_free_mb=1)
        self.assertEqual(check_memory_availability(manifest, snap)['status'], 'Unsupported')

    def test_material_quality_and_plan_do_not_depend_on_host_ram(self):
        reference = None
        for free in (0, 100, 1000, 64000):
            snap = {'ram_free_mb': free, 'devices': [{'id': '0', 'free_mb': 7800}]}
            value = (automatic_atlas(snap, 3000000), resource_plan(snap, atlas_size=4096))
            if reference is None: reference = value
            self.assertEqual(value, reference)
        self.assertEqual(reference[0], 4096)

    def test_zero_host_ram_does_not_wait_for_material_admission(self):
        snap = {'ram_free_mb': 0, 'devices': [{'id': '0', 'free_mb': 7800}]}
        with patch('genie3d_api.hardware_arbiter.memory_snapshot', return_value=snap) as snapshot, \
             patch('genie3d_api.materials.supermat_runtime.time.sleep') as sleep:
            size, _ = wait_for_resources(atlas_size=4096)
        self.assertEqual(size, 4096); snapshot.assert_called_once(); sleep.assert_not_called()

    def test_batch_admission_ignores_host_ram_but_respects_gpu_and_worker_owners(self):
        arbiter = HardwareArbiter()
        snap = {'ram_free_mb': 0, 'devices': [{'id': '0', 'free_mb': 7000}]}
        self.assertTrue(arbiter.acquire_batch('one', '0', 64000, 3072, snap, max_workers=8)[0])
        self.assertTrue(arbiter.acquire_batch('two', '0', 64000, 3072, snap, max_workers=8)[0])
        self.assertFalse(arbiter.acquire_batch('three', '0', 64000, 3072, snap, max_workers=8)[0])
        self.assertFalse(arbiter.acquire_exclusive('interactive'))
        arbiter.release('one'); arbiter.release('two')
        self.assertTrue(arbiter.acquire_exclusive('interactive'))

    def test_zero_physical_and_commit_samples_do_not_abort_or_wait(self):
        from genie3d_api.isolated_worker import _wait_for_memory
        monitor = MemoryPressure(clock=lambda: 100000.)
        for commit in (None, 0, 1):
            monitor.check(0, commit, lambda _: None)
        with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)), \
             patch('genie3d_api.isolated_worker.time.sleep') as sleep:
            _wait_for_memory(lambda _: None, lambda: None)
        sleep.assert_not_called()

    def test_actual_allocation_failure_keeps_surface_source_and_error(self):
        source = trimesh.creation.box(); vertices, faces = source.vertices.copy(), source.faces.copy()
        with tempfile.TemporaryDirectory() as folder, \
             patch('genie3d_api.surfaces.finish.require_runtime', return_value={'python': 'fixture'}), \
             patch('genie3d_api.isolated_worker.run_isolated', side_effect=MemoryError('actual allocator failure')):
            result, report = finish_mesh(source, Path(folder) / 'work')
        self.assertIs(result, source); self.assertFalse(report['accepted'])
        self.assertIn('actual allocator failure', report['reason'])
        np.testing.assert_array_equal(source.vertices, vertices); np.testing.assert_array_equal(source.faces, faces)

    @unittest.skipUnless(Path('output/experiments/surface-rebuild-build/Release/genie-subdivision.exe').exists(), 'native evaluator unavailable')
    def test_native_evaluator_and_audit_continue_under_zero_reported_ram(self):
        from genie3d_api.surfaces.subdivision import document, build_basis, evaluate
        from genie3d_api.surfaces.validity_v2 import audit_mesh
        doc = document([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], [[0, 1, 2, 3]])
        with tempfile.TemporaryDirectory() as folder, \
             patch('psutil.virtual_memory', return_value=SimpleNamespace(available=0)):
            basis = build_basis(doc, resolution=2, work_dir=Path(folder) / 'basis')
            self.assertTrue(np.isfinite(evaluate(doc, basis)['positions']).all())
            audit = audit_mesh(trimesh.creation.box(), Path(folder) / 'audit')
            self.assertTrue(audit['no_detected_defects'])


if __name__ == '__main__': unittest.main()
