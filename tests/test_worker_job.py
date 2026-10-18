import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
import psutil
from genie3d_api.worker_job import WorkerJob


@unittest.skipUnless(os.name == 'nt', 'Windows kernel ownership')
class WorkerJobTests(unittest.TestCase):
    def test_close_reaps_child_never_enumerated_by_supervisor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ready, release = root/'ready', root/'release'
            script = ('import subprocess,sys,time;from pathlib import Path;'
                      'p=Path(sys.argv[1]);'
                      '\nwhile not (p/"release").exists(): time.sleep(.02)\n'
                      'c=subprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"]);'
                      '(p/"ready").write_text(str(c.pid));time.sleep(60)')
            proc = subprocess.Popen([sys.executable, '-c', script, directory],
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            job = WorkerJob()
            child = None
            try:
                job.assign(proc)
                release.touch()
                deadline = time.monotonic()+5
                while not ready.exists() and time.monotonic() < deadline:
                    time.sleep(.02)
                self.assertTrue(ready.exists())
                child = psutil.Process(int(ready.read_text()))
                job.close()  # No descendant enumeration/kill performed by us.
                proc.wait(timeout=5)
                _, alive = psutil.wait_procs([child], timeout=5)
                self.assertFalse(alive)
            finally:
                job.close()
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
                if child and child.is_running():
                    child.kill()
