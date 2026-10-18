"""Run with the project venv (uvicorn and numpy required)."""
import subprocess
import sys
import unittest


class DesktopRuntimeTests(unittest.TestCase):
    def worker(self, body):
        return subprocess.Popen([
            sys.executable, "-c",
            "import sys, threading, time; from types import SimpleNamespace; "
            "from genie3d_api.desktop_runtime import watch_parent; "
            "server=SimpleNamespace(should_exit=False); "
            "threading.Thread(target=watch_parent,args=(server,sys.stdin),daemon=True).start(); " + body,
        ], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def finish(self, process):
        try:
            process.wait(timeout=5)
            self.assertEqual(process.returncode, 0, process.stderr.read().decode(errors="replace"))
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            for stream in (process.stdin, process.stdout, process.stderr):
                stream.close()

    def test_numpy_import_with_open_idle_shutdown_pipe(self):
        process = self.worker("import numpy; assert not server.should_exit")
        self.finish(process)

    def test_shutdown_byte_and_parent_eof(self):
        for eof in (False, True):
            process = self.worker("\nfor _ in range(60):\n if server.should_exit: break\n time.sleep(.05)\nassert server.should_exit")
            if eof:
                process.stdin.close()
            else:
                process.stdin.write(b"shutdown\n")
                process.stdin.flush()
            self.finish(process)


if __name__ == "__main__":
    unittest.main()
