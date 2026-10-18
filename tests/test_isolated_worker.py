import sys
import unittest
from unittest.mock import patch
import subprocess
import psutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from genie3d_api.isolated_worker import run_isolated, run_hunyuan_candidate, _wait_for_memory
from genie3d_api.error_formatter import ReconstructionQualityError, ReconstructionResourceError, ReconstructionWorkerCrash, format_error


class IsolatedWorkerTests(unittest.TestCase):
    def test_native_error_survives_nested_protocol_and_formatter(self):
        with self.assertRaises(ReconstructionWorkerCrash) as caught:
            run_isolated('genie3d_api.isolated_worker:_selftest_target', kwargs={'fail': 'native'})
        self.assertEqual(format_error(caught.exception, ''), 'selftest native crash')

    @unittest.skipUnless(sys.platform == 'win32', 'Windows native exit code')
    def test_hard_native_exit_has_diagnostic_and_reaps_worker(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ReconstructionWorkerCrash) as caught:
                run_isolated('genie3d_api.isolated_worker:_selftest_target',
                             kwargs={'fail': 'native_exit'}, work_dir=directory)
            self.assertIn('0xC0000005', str(caught.exception))
            logs = list(Path(directory).glob('*.worker.log'))
            self.assertEqual(len(logs), 1)
            pid = int(next(line.split('=')[1] for line in logs[0].read_text().splitlines()
                           if line.startswith('worker_pid=')))
            self.assertFalse(psutil.pid_exists(pid))

    def test_native_candidate_retry_preserves_inputs_and_settings(self):
        logs = []
        arguments = {'args': ['photo.png', 'prior.glb'],
                     'kwargs': {'seed': 42, 'steps': 40, 'octree_res': 256}, 'work_dir': 'cache'}
        with patch('genie3d_api.isolated_worker.run_isolated',
                   side_effect=[ReconstructionWorkerCrash('access violation'), {'path': 'prior.glb'}]) as run:
            self.assertEqual(run_hunyuan_candidate(log=logs.append, **arguments), {'path': 'prior.glb'})
        self.assertEqual(run.call_count, 2)
        for key, value in arguments.items():
            self.assertEqual(run.call_args_list[0].kwargs[key], value)
            self.assertEqual(run.call_args_list[1].kwargs[key], value)
        self.assertEqual(run.call_args_list[1].kwargs['cpu_threads'], 1)
        self.assertTrue(any('retrying' in message for message in logs))

    def test_native_candidate_retry_is_bounded(self):
        with patch('genie3d_api.isolated_worker.run_isolated',
                   side_effect=ReconstructionWorkerCrash('access violation')) as run:
            with self.assertRaises(ReconstructionWorkerCrash):
                run_hunyuan_candidate()
        self.assertEqual(run.call_count, 2)

    def test_other_failures_and_cancellation_never_retry(self):
        for error in (ReconstructionResourceError('memory'), ReconstructionQualityError('quality'),
                      RuntimeError('cancelled'), ValueError('bad input')):
            with self.subTest(error=error), patch('genie3d_api.isolated_worker.run_isolated', side_effect=error) as run:
                with self.assertRaises(type(error)):
                    run_hunyuan_candidate()
                self.assertEqual(run.call_count, 1)
        with patch('genie3d_api.isolated_worker.run_isolated',
                   side_effect=ReconstructionWorkerCrash('access violation')) as run:
            with self.assertRaisesRegex(RuntimeError, 'cancelled'):
                run_hunyuan_candidate(check_cancel=lambda: (_ for _ in ()).throw(RuntimeError('cancelled')))
        self.assertEqual(run.call_count, 1)

    def test_candidate_cpu_profile_is_local_to_child(self):
        import os
        original = subprocess.Popen
        profiles = []
        def spawn(*args, **kwargs):
            profiles.append(kwargs['env'])
            # Execute only the fixture, never a real model, while inspecting the
            # exact environment passed to Popen by the production candidate path.
            import json
            spec = Path(args[0][-1])
            data = json.loads(spec.read_text())
            data['target'] = 'genie3d_api.isolated_worker:_selftest_target'
            spec.write_text(json.dumps(data))
            return original(*args, **kwargs)
        before = dict(os.environ)
        with patch('subprocess.Popen', side_effect=spawn), patch('genie3d_api.isolated_worker._wait_for_memory'):
            for threads in (None, 1):
                run_isolated('genie3d_api.fusion_pipeline:generate_hunyuan_prior_isolated', cpu_threads=threads)
        for profile, expected in zip(profiles, ('2', '1')):
            for variable in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'GENIE_WORKER_CPU_THREADS'):
                self.assertEqual(profile[variable], expected)
            self.assertEqual(profile['PYTHONFAULTHANDLER'], '1')
        self.assertEqual(dict(os.environ), before)

    def test_memory_error_during_tracking_still_reaps_worker(self):
        processes = []
        original = subprocess.Popen
        def spawn(*args, **kwargs):
            process = original(*args, **kwargs)
            processes.append(process)
            return process
        error = OSError('paging file too small')
        error.winerror = 1455
        with patch('psutil.Process.children', side_effect=error), patch('subprocess.Popen', side_effect=spawn):
            with self.assertRaisesRegex(ReconstructionResourceError, 'committed memory'):
                run_isolated('genie3d_api.isolated_worker:_selftest_target', kwargs={'fail': 'hang'})
        self.assertTrue(processes)
        self.assertTrue(all(process.poll() is not None for process in processes))

    def test_memory_reserve_stops_fusion_worker(self):
        from types import SimpleNamespace
        with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=128*1024**2)), \
             patch('genie3d_api.isolated_worker._wait_for_memory'), \
             patch('genie3d_api.worker_pressure.MemoryPressure.check', side_effect=ReconstructionResourceError('sustained memory pressure')):
            with self.assertRaisesRegex(ReconstructionResourceError, 'sustained memory pressure'):
                run_isolated('genie3d_api.fusion_pipeline:run_hybrid_reconstruction',args=[[], 'unused.glb'])

    def test_memory_wait_recovers_without_starting_under_pressure(self):
        from types import SimpleNamespace
        logs = []
        with patch('psutil.virtual_memory', side_effect=[SimpleNamespace(available=n*1024**2) for n in (500, 800, 2000)]), \
             patch('genie3d_api.isolated_worker.time.sleep') as sleep:
            _wait_for_memory(logs.append, lambda: None)
        self.assertEqual(sleep.call_count, 2)
        self.assertIn('Waiting for memory release', logs[0])
        self.assertIn('Memory ready', logs[-1])

    def test_memory_wait_timeout_and_cancellation(self):
        from types import SimpleNamespace
        logs = []
        with patch('psutil.virtual_memory', return_value=SimpleNamespace(available=500*1024**2)):
            _wait_for_memory(logs.append, lambda: None, timeout_s=0)
            self.assertTrue(any('Proceeding under low memory' in l for l in logs))
            with self.assertRaisesRegex(RuntimeError, 'cancelled'):
                _wait_for_memory(lambda _: None, lambda: (_ for _ in ()).throw(RuntimeError('cancelled')))

    def test_resource_failure_is_not_quality_fallback(self):
        with self.assertRaises(ReconstructionResourceError) as caught:
            run_isolated('genie3d_api.isolated_worker:_selftest_target', kwargs={'fail': 'resource'})
        self.assertNotIsInstance(caught.exception, ReconstructionQualityError)
        self.assertEqual(format_error(caught.exception, ''), 'selftest memory failure')

    def test_successful_isolated_execution_returns_result(self):
        logs = []
        progresses = []
        result = run_isolated(
            "genie3d_api.isolated_worker:_selftest_target",
            kwargs={"size_mb": 5},
            log=logs.append,
            progress=progresses.append,
        )
        self.assertEqual(result, {"bytes": 5 * 1024 * 1024})
        self.assertIn("allocated", logs)
        self.assertIn(0.5, progresses)

    def test_quality_error_is_preserved_across_process_boundary(self):
        with self.assertRaises(ReconstructionQualityError) as ctx:
            run_isolated(
                "genie3d_api.isolated_worker:_selftest_target",
                kwargs={"fail": "quality"},
            )
        self.assertIn("selftest quality failure", str(ctx.exception))

    def test_cancellation_terminates_child_process(self):
        cancelled = False

        def cancel_check():
            nonlocal cancelled
            if not cancelled:
                cancelled = True
                raise RuntimeError("user cancelled")

        with self.assertRaisesRegex(RuntimeError, "user cancelled"):
            run_isolated(
                "genie3d_api.isolated_worker:_selftest_target",
                kwargs={"fail": "hang"},
                check_cancel=cancel_check,
            )

    def test_unauthorized_target_rejected(self):
        with self.assertRaises(ValueError):
            run_isolated("os:system", args=["echo 1"])

    def test_nested_cancellation_reaps_owned_children(self):
        pids = []
        def log(message):
            if message.startswith("worker_pid="):
                pids.append(int(message.split("=")[1]))
        def cancel():
            if len(pids) >= 2:
                raise RuntimeError("cancel nested workers")
        with self.assertRaisesRegex(RuntimeError, "cancel nested workers"):
            run_isolated("genie3d_api.isolated_worker:_selftest_target",
                kwargs={"fail": "nested"}, log=log, check_cancel=cancel, timeout_s=10)
        self.assertEqual(len(pids), 2)
        self.assertFalse(any(psutil.pid_exists(pid) for pid in pids))

    def test_timeout_and_crash_are_not_success(self):
        with self.assertRaisesRegex(RuntimeError, "timed out"):
            run_isolated("genie3d_api.isolated_worker:_selftest_target", kwargs={"fail": "hang"}, timeout_s=.2)
        with self.assertRaisesRegex(RuntimeError, "selftest crash"):
            run_isolated("genie3d_api.isolated_worker:_selftest_target", kwargs={"fail": "crash"})

    def test_hard_parent_crash_releases_nested_worker(self):
        pids = []
        def log(message):
            if message.startswith('worker_pid='):
                pids.append(int(message.split('=')[1]))
        with self.assertRaisesRegex(RuntimeError, 'exited unexpectedly'):
            run_isolated('genie3d_api.isolated_worker:_selftest_target',
                kwargs={'fail': 'nested_crash', 'size_mb': 8}, log=log, timeout_s=10)
        self.assertEqual(len(pids), 2)
        self.assertFalse(any(psutil.pid_exists(pid) for pid in pids))


if __name__ == "__main__":
    unittest.main()
