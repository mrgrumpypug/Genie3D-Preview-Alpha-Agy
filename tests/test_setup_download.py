import hashlib
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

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


if __name__ == '__main__':
    unittest.main()
