import unittest
from genie3d_api.worker_pressure import MemoryPressure
from genie3d_api.error_formatter import ReconstructionResourceError


class PressureTests(unittest.TestCase):
    def test_low_physical_with_commit_headroom_is_not_cancelled(self):
        now = [0.]
        guard = MemoryPressure(clock=lambda: now[0])
        for t in (0, 20, 120):
            now[0] = t
            guard.check(10*1024**2, 4*1024**3, lambda _: None)

    def test_persistent_low_reported_physical_and_commit_never_aborts(self):
        now = [0.]
        guard = MemoryPressure(clock=lambda: now[0])
        guard.check(100, 100, lambda _: None)
        now[0] = 9
        guard.check(2*1024**3, 2*1024**3, lambda _: None)
        now[0] = 10
        guard.check(100, 100, lambda _: None)
        now[0] = 19
        guard.check(100, 100, lambda _: None)
        now[0] = 20
        for commit in (100, 0, None):
            now[0] = 3600
            guard.check(0, commit, lambda _: None)
