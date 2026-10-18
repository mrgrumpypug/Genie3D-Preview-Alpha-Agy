"""Distinguish transient physical pressure from exhausted Windows commitment."""
import os
import time
import ctypes


def available_commit():
    if os.name != 'nt':
        return None
    class Status(ctypes.Structure):
        _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in
            ('total_physical', 'available_physical', 'total_commit', 'available_commit',
             'total_virtual', 'available_virtual', 'extended_virtual')]
    status = Status()
    status.length = ctypes.sizeof(status)
    return int(status.available_commit) if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)) else None


class MemoryPressure:
    def __init__(self, grace_seconds=10., clock=time.monotonic):
        self.since = None
        self.warned = False
        self.clock = clock
        self.grace_seconds = grace_seconds

    def check(self, available, commit, log):
        from genie3d_api.error_formatter import ReconstructionResourceError
        reserve = 768*1024**2
        if available >= reserve:
            self.since = None
            self.warned = False
            return
        if not self.warned:
            log('Physical RAM is under pressure; monitoring committed-memory headroom. '
                'A brief physical RAM dip does not cancel reconstruction.')
            self.warned = True
        # Paging/working-set reclamation may keep a busy job healthy. Do not
        # terminate solely for low available physical RAM when commit is ample.
        if commit is not None and commit >= reserve:
            self.since = None
            return
        now = self.clock()
        if self.since is None:
            self.since = now
        if now-self.since >= self.grace_seconds:
            reason = 'physical and committed memory' if commit is not None else 'physical memory (commit measurement unavailable)'
            raise ReconstructionResourceError(
                f'Reconstruction stopped after sustained low {reason} for {self.grace_seconds:g} seconds. '
                'Completed stages are preserved; geometry resolution is unchanged.')
