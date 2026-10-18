"""Borrowed reconstruction photos must survive failed re-fusion jobs."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class InputOwnershipTests(unittest.TestCase):
    def test_cleanup_distinguishes_uploads_from_saved_photos(self):
        from genie3d_api.gen_runner import GenerationJob
        for cached in (False, True):
            with self.subTest(cached=cached), tempfile.TemporaryDirectory() as folder:
                photo = Path(folder)/'photo.png'
                photo.write_bytes(b'preserved photo fixture')
                job = GenerationJob('ownership-fixture', photo_paths=[str(photo)],
                                    cached_fusion_only=cached)
                with patch('genie3d_api.gen_runner.start_resource_monitor'), \
                     patch('genie3d_api.gen_runner.release_generation_models') as release, \
                     patch('genie3d_api.gen_runner.release_hardware_lock'), \
                     patch('torch.cuda.is_available', return_value=False), \
                     patch('genie3d_api.isolated_worker.run_isolated', side_effect=lambda *a, **k: self._worker_failure(release)):
                    job.run()
                self.assertEqual(release.call_count, 2)
                self.assertEqual(job.status, 'FAILED')
                self.assertEqual(photo.exists(), cached)
                if cached:
                    self.assertEqual(photo.read_bytes(), b'preserved photo fixture')

    def _worker_failure(self, release):
        self.assertEqual(release.call_count, 1, 'Release API model owners before spawning reconstruction')
        raise RuntimeError('fixture failure')


if __name__ == '__main__':
    unittest.main()
