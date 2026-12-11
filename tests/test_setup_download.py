import hashlib
import asyncio
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from genie3d_api.setup_download import download, verified


class DownloadTests(unittest.TestCase):
    def test_saved_partial_resumes_and_wrong_range_is_rejected(self):
        payload = b'correct-model-content' * 1000
        requests = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                offset = int(self.headers.get('Range', 'bytes=0-')[6:-1])
                requests.append((self.path, offset))
                if self.path == '/missing':
                    self.send_error(503)
                    return
                self.send_response(206 if offset else 200)
                if offset:
                    start = offset + 1 if self.path == '/bad-range' else offset
                    self.send_header('Content-Range', f'bytes {start}-{len(payload)-1}/{len(payload)}')
                self.send_header('Content-Length', str(len(payload) - offset))
                self.end_headers()
                self.wfile.write(payload[offset:])

            def log_message(self, *_):
                pass

        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as folder:
                target = Path(folder) / 'model.bin'
                target.with_suffix('.bin.partial').write_bytes(payload[:123])
                spec = dict(size=len(payload), sha256=hashlib.sha256(payload).hexdigest())
                base = f'http://127.0.0.1:{server.server_port}'
                download([base + '/missing', base + '/bad-range', base + '/model'], target, spec)
                self.assertTrue(verified(target, spec))
                self.assertIn(('/model', 123), requests)
                self.assertFalse(target.with_suffix('.bin.partial').exists())
                count = len(requests)
                download([base + '/missing'], target, spec)
                self.assertEqual(len(requests), count, 'verified files must work offline')
                target.write_bytes(b'x' * len(payload))
                self.assertFalse(verified(target, spec), 'equal length alone is not verification')
                blob_spec = dict(size=len(payload), git_blob=hashlib.sha1(
                    f'blob {len(payload)}\0'.encode() + payload).hexdigest())
                target.write_bytes(payload)
                self.assertTrue(verified(target, blob_spec), 'small HF files use their Git blob digest')
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_installed_backend_starts_and_stops_scheduled_runs(self):
        from genie3d_api import installer_setup

        calls = Mock()
        calls.stop_schedules = AsyncMock()
        calls.stop_notifications = AsyncMock()
        calls.stop_batches = AsyncMock()
        with patch.object(installer_setup, '_backend', None), patch.object(installer_setup.app, 'mount') as mount, patch.object(installer_setup, 'configure_runtime_path') as configure:
            with patch('genie3d_api.server', calls, create=True):
                with patch.object(sys, 'path', sys.path.copy()), patch.object(sys, 'executable', sys.executable):
                    installer_setup.activate_backend()
                    installer_setup.activate_backend()
            mount.assert_called_once_with('/', calls.app)
            calls.begin_batch_recovery.assert_called_once()
            calls.begin_schedule_engine.assert_called_once()
            configure.assert_called_once()

            async def close_installed_app():
                async with installer_setup.installed_lifespan(installer_setup.app):
                    pass

            asyncio.run(close_installed_app())
            calls.stop_schedules.assert_awaited_once()
            calls.stop_notifications.assert_awaited_once()
            calls.stop_batches.assert_awaited_once()

    def test_installed_desktop_can_preflight_schedule_updates_and_deletes(self):
        from fastapi.testclient import TestClient

        from genie3d_api.installer_setup import app

        client = TestClient(app)
        for path, method in [('/schedules/example', 'PATCH'), ('/schedules/example', 'DELETE'),
                             ('/notifications/example', 'DELETE')]:
            with self.subTest(path=path, method=method):
                response = client.options(path, headers={
                    'Origin': 'http://tauri.localhost',
                    'Access-Control-Request-Method': method,
                    'Access-Control-Request-Headers': 'Content-Type',
                })
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers['access-control-allow-origin'], 'http://tauri.localhost')


if __name__ == '__main__':
    unittest.main()
