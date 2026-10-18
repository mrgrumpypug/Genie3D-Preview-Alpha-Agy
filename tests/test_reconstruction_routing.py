"""Routing and endpoint tests with DA3 inference isolated behind a recorder."""
import ast
import asyncio
import io
import json
import os
import sys
import types
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from genie3d_api.reconstruction_router import ReconstructionInput, resolve_reconstruction


class RouterTests(unittest.TestCase):
    def test_one_image_preserves_hunyuan_single_view(self):
        route = resolve_reconstruction(ReconstructionInput(1, "single"))
        self.assertEqual(route.model_id, "hunyuan3d-2.1")

    def test_unordered_photos_use_apache_da3_without_labels(self):
        route = resolve_reconstruction(ReconstructionInput(3, "photos"))
        self.assertEqual(route.model_id, "da3-base")
        self.assertEqual(route.capability, "unordered_photos_to_mesh")

    def test_invalid_counts_labels_and_overrides_are_rejected(self):
        for inputs in (
            ReconstructionInput(2, "single"),
            ReconstructionInput(1, "photos"),
            ReconstructionInput(21, "photos"),
            ReconstructionInput(2, "photos", ("front", "left")),
        ):
            with self.assertRaises(ValueError):
                resolve_reconstruction(inputs)
        with self.assertRaises(ValueError):
            resolve_reconstruction(ReconstructionInput(2, "photos"), "hunyuan3d-2.1")


class EndpointTests(unittest.TestCase):
    def test_photo_upload_submits_unordered_paths_and_bounds_sources(self):
        from fastapi import FastAPI, File, Form, HTTPException, UploadFile
        from fastapi.testclient import TestClient
        from typing import List, Optional
        from PIL import Image
        import genie3d_api
        from genie3d_api.orchestrator import installation, preflight
        from genie3d_api import segmentation

        app = FastAPI()
        calls = []
        runner = types.ModuleType("genie3d_api.gen_runner")
        runner.is_busy = lambda: False
        runner.submit_job = lambda job_id, **kwargs: calls.append((job_id, kwargs)) or types.SimpleNamespace()
        tree = ast.parse((ROOT / "genie3d_api/server.py").read_text(encoding="utf-8"))
        function = next(node for node in tree.body if isinstance(node, ast.AsyncFunctionDef) and node.name == "reconstruct")

        output_dir = ROOT / "output"
        output_dir.mkdir(exist_ok=True)
        with patch.dict(sys.modules, {"genie3d_api.gen_runner": runner}), \
             patch.object(genie3d_api, "gen_runner", runner, create=True), \
             patch.object(installation, "inspect_installation", return_value={"installed": True}), \
             patch.object(segmentation, "purge_all_segmentation_vram") as segmentation_purge, \
             patch.object(preflight, "check_memory_availability", return_value={"status": "Comfortable", "free_ram_mb": 12000}):
            namespace = {
                "app": app, "File": File, "Form": Form, "HTTPException": HTTPException,
                "UploadFile": UploadFile, "List": List, "Optional": Optional, "json": json, "asyncio": asyncio,
                "io": io, "os": os, "uuid": uuid, "OUTPUT_DIR": str(output_dir),
                "_generate_route_lock": asyncio.Lock(), "gpu_lifecycle_lock": asyncio.Lock(),
                "_active_jobs": {},
            }
            exec(compile(ast.Module(body=[function], type_ignores=[]), "server.py", "exec"), namespace)
            client = TestClient(app)
            data = io.BytesIO()
            Image.new("RGBA", (1800, 900), (80, 100, 150, 255)).save(data, format="PNG")
            files = [
                ("images", ("angle-a.png", data.getvalue(), "image/png")),
                ("images", ("angle-b.png", data.getvalue(), "image/png")),
                ("source_images", ("source-a.png", data.getvalue(), "image/png")),
                ("source_images", ("source-b.png", data.getvalue(), "image/png")),
            ]
            response = client.post(
                "/reconstruct", files=files,
                data={"input_kind": "photos", "views": "[]", "octree_res": "192"},
            )
            self.assertEqual(response.status_code, 200, response.text)
            args = calls[0][1]
            self.assertEqual(args["model_version"], "da3-base")
            self.assertEqual(len(args["photo_paths"]), 2)
            self.assertEqual(len(args["mask_paths"]), 2)
            self.assertNotEqual(args["photo_paths"], args["mask_paths"])
            self.assertEqual(args["octree_res"], 192)
            for saved_path in args["photo_paths"] + args["mask_paths"]:
                with Image.open(saved_path) as saved:
                    self.assertEqual(saved.size, (1800, 900), 'original photo detail must survive upload')
            self.assertEqual(segmentation_purge.call_count, 1)

            labelled = client.post(
                "/reconstruct", files=files,
                data={"input_kind": "photos", "views": '["front","left"]'},
            )
            self.assertEqual(labelled.status_code, 422)
            self.assertEqual(len(calls), 1)
            for saved_path in args["photo_paths"] + args["mask_paths"]:
                Path(saved_path).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
