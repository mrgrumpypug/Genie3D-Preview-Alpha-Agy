"""Exercise the documentation harness in isolated workspaces, without app imports."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ContextHarnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "scripts").mkdir()
        shutil.copyfile(Path(__file__).resolve().parents[1] / "scripts/agent_context.py",
                        self.root / "scripts/agent_context.py")
        files = {
            "AGENTS.md": "Read the project rules.",
            "README.md": "Project", "CHANGELOG.md": "History",
            "docs/skills/genie-task/SKILL.md": "Workflow",
            "docs/agent/STATE.md": "Current state",
            "docs/agent/ARCHITECTURE.md": "Architecture",
            "genie3d_api/server.py": '@app.get("/health")\nasync def health():\n    return {}\n',
        }
        for name, content in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        self.assertEqual(self.run_tool("refresh").returncode, 0)

    def run_tool(self, *args):
        return subprocess.run([sys.executable, str(self.root / "scripts/agent_context.py"), *args],
                              capture_output=True, text=True)

    def test_baseline_and_source_change(self):
        self.assertEqual(self.run_tool("check").returncode, 0)
        index = (self.root / "docs/agent/generated/source-index.md").read_text()
        self.assertIn("| GET | `/health`", index)
        with (self.root / "genie3d_api/server.py").open("a") as handle:
            handle.write("\n# changed\n")
        result = self.run_tool("check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Source drift", result.stderr)

    def test_broken_link_fails(self):
        (self.root / "README.md").write_text("[bad](missing.md)")
        self.assertIn("Broken local link", self.run_tool("check").stderr)

    def test_windows_clone_line_endings_preserve_source_fingerprints(self):
        source = self.root / 'genie3d_api/server.py'
        source.write_bytes(source.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
        self.assertEqual(self.run_tool('check').returncode, 0)

    def test_downloaded_model_code_is_not_source_baseline(self):
        cached = self.root / 'genie3d_api/models/birefnet/private-cache.py'
        cached.parent.mkdir(parents=True)
        cached.write_text('# downloaded model code, absent from fresh clones\n')
        self.assertEqual(self.run_tool('check').returncode, 0)

    def test_packet_budget_does_not_emit_partial_context(self):
        self.assertEqual(self.run_tool("packet").returncode, 0)
        result = self.run_tool("packet", "--max-chars", "1")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_task_path_escape_rejected(self):
        result = self.run_tool("packet", "--task", "../../private")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
