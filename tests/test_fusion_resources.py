"""Stage memory attribution without models or a desktop dependency."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import psutil
from genie3d_api.fusion_resources import memory_snapshot


def process(pid, name):
    result = Mock(pid=pid)
    result.name.return_value = name
    result.memory_info.return_value = SimpleNamespace(rss=100, private=200)
    result.children.return_value = []
    result.parents.return_value = []
    return result


class MemorySnapshotTests(unittest.TestCase):
    def test_attributes_desktop_and_workers_without_command_lines(self):
        root = process(10, 'python.exe')
        worker = process(11, 'python.exe')
        desktop = process(1, 'app.exe')
        renderer = process(2, 'msedgewebview2.exe')
        root.children.return_value = [worker]
        root.parents.return_value = [desktop]
        desktop.children.return_value = [root, worker, renderer]
        with patch('genie3d_api.fusion_resources.psutil.Process', return_value=root), \
             patch('genie3d_api.fusion_resources.psutil.virtual_memory', return_value=SimpleNamespace(available=500)):
            result = memory_snapshot()
        self.assertTrue(result['desktop_observed'])
        self.assertFalse(result['incomplete'])
        self.assertEqual(result['system_available_bytes'], 500)
        self.assertEqual({p['pid']: p['role'] for p in result['processes']},
                         {1: 'desktop_or_backend', 10: 'coordinator', 11: 'worker', 2: 'webview'})
        for owner in (root, worker, desktop, renderer):
            owner.cmdline.assert_not_called()

    def test_exited_child_keeps_other_measurements_and_marks_partial(self):
        root = process(10, 'python.exe')
        child = process(11, 'python.exe')
        child.memory_info.side_effect = psutil.NoSuchProcess(11)
        root.children.return_value = [child]
        with patch('genie3d_api.fusion_resources.psutil.Process', return_value=root), \
             patch('genie3d_api.fusion_resources.psutil.virtual_memory', return_value=SimpleNamespace(available=500)):
            result = memory_snapshot()
        self.assertTrue(result['incomplete'])
        self.assertFalse(result['desktop_observed'])
        self.assertEqual([p['pid'] for p in result['processes']], [10])


if __name__ == '__main__':
    unittest.main()
