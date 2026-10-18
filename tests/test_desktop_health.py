"""Exercise the real health handler without importing the model stack."""
import ast
import asyncio
from pathlib import Path
from types import SimpleNamespace
import unittest


class DesktopHealthTests(unittest.TestCase):
    def health(self, modules):
        tree = ast.parse((Path(__file__).parents[1] / "genie3d_api/server.py").read_text(encoding="utf-8"))
        handler = next(node for node in tree.body if isinstance(node, ast.AsyncFunctionDef) and node.name == "health")
        handler.decorator_list = []
        namespace = {"sys": SimpleNamespace(modules=modules)}
        exec(compile(ast.Module(body=[handler], type_ignores=[]), "health", "exec"), namespace)
        return asyncio.run(namespace["health"]())

    def test_cold_probe_does_not_import_or_initialize_models(self):
        modules = {}
        result = self.health(modules)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["lifecycle_state"], "IDLE")
        self.assertEqual(modules, {})

    def test_loaded_generation_state_is_preserved(self):
        result = self.health({
            "genie3d_api.orchestrator.model_orchestrator": SimpleNamespace(
                _global_orchestrator=SimpleNamespace(is_busy=lambda: True)),
        })
        self.assertEqual(result["lifecycle_state"], "GENERATING")

    def test_partially_imported_modules_do_not_block_liveness(self):
        result = self.health({"genie3d_api.gen_runner": SimpleNamespace()})
        self.assertEqual(result["status"], "ok")


if __name__ == "__main__":
    unittest.main()
