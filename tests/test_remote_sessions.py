import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import trimesh
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from genie3d_api import companion_receiver, remote_session_routes, server
from genie3d_api.project_service import ProjectService
from genie3d_api.remote_sessions import RemoteSessionManager
from genie3d_api.telemetry_hub import telemetry_hub


class RemoteSessionsAndTelemetryTests(unittest.TestCase):
    def test_isolated_headless_sessions_and_telemetry_endpoints(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            mgr = RemoteSessionManager(
                db_path=tmp / "remote_sessions.db",
                files_root=tmp / "remote_files",
            )
            proj_dir = tmp / "projects"
            proj_dir.mkdir(parents=True, exist_ok=True)

            img_buf = io.BytesIO()
            Image.new("RGBA", (64, 64), (50, 120, 220, 255)).save(img_buf, format="PNG")
            img_bytes = img_buf.getvalue()
            mesh_bytes = trimesh.creation.icosphere(subdivisions=2, radius=1.0).export(file_type="glb")

            ProjectService.save_project(
                destination_path=str(proj_dir / "alpha.genie3d"),
                project_state={"name": "Alpha Car", "uuid": "proj-alpha", "revision": 2},
                source_image_bytes=img_bytes,
                mask_image_bytes=img_bytes,
                mesh_glb_bytes=mesh_bytes,
            )

            app = FastAPI()
            app.include_router(remote_session_routes.router)
            client = TestClient(app)

            with (
                mock.patch.object(remote_session_routes, "remote_sessions", mgr),
                mock.patch.object(companion_receiver, "_projects_dirs", return_value=[proj_dir]),
            ):
                # Device A opens Alpha Car; Device B edits its own prompt independently
                open_a = client.post("/remote-sessions/dev-a/projects/open", json={"projectId": "proj-alpha"})
                self.assertEqual(open_a.status_code, 200, open_a.text)
                snap_a = open_a.json()
                self.assertEqual(snap_a["project"], "Alpha Car")
                self.assertEqual(snap_a["stage"], "Result")
                self.assertEqual(snap_a["sessionMode"], "headless")
                self.assertEqual(snap_a["preview3d"]["format"], "octa_atlas_v1")
                self.assertTrue(snap_a["preview3d"]["hasNormals"])

                # Fetch octahedral impostor asset by SHA-256
                sha = snap_a["preview3d"]["sha256"]
                asset_res = client.get(f"/remote-sessions/assets/preview/{sha}")
                self.assertEqual(asset_res.status_code, 200)
                self.assertEqual(asset_res.headers["content-type"], "application/x-genie-octa-atlas")
                self.assertTrue(asset_res.content.startswith(b"GOCT"))

                # Device B remains completely isolated on its own Input workspace
                edit_b = client.post("/remote-sessions/dev-b/edit", json={"field": "prompt", "value": "Sci-fi rover"})
                self.assertEqual(edit_b.status_code, 200)
                snap_b = edit_b.json()
                self.assertEqual(snap_b["stage"], "Input")
                self.assertEqual(snap_b["prompt"], "Sci-fi rover")

                # Device A headless preview_edit updates lighting/material without desktop Viewport3D
                edit_preview = client.post(
                    "/remote-sessions/dev-a/action",
                    json={"action": "preview_edit", "value": json.dumps({"op": "set_lighting", "lighting": "dramatic"})},
                )
                self.assertEqual(edit_preview.status_code, 200)
                self.assertEqual(edit_preview.json()["preview3d"]["editState"]["lighting"], "dramatic")

                # Telemetry hub reflects hardware stats injected from Tauri
                telemetry_hub.update_hardware_stats(
                    {
                        "cpuUsagePercent": 24.5,
                        "ramUsedBytes": 8 * 1024 * 1024 * 1024,
                        "ramTotalBytes": 32 * 1024 * 1024 * 1024,
                        "gpuUsagePercent": 88.0,
                        "vramUsedBytes": 6 * 1024 * 1024 * 1024,
                        "vramTotalBytes": 8 * 1024 * 1024 * 1024,
                        "gpuName": "NVIDIA Test GPU",
                    }
                )
                tel_res = client.get("/remote-sessions/dev-a/telemetry")
                self.assertEqual(tel_res.status_code, 200)
                tel = tel_res.json()
                self.assertEqual(tel["host"]["gpuPct"], 88.0)
                self.assertEqual(tel["host"]["vramTotalMb"], 8192)

    def test_server_live_impostor_endpoint(self):
        glb = trimesh.creation.icosphere(subdivisions=2, radius=1.0).export(file_type="glb")
        client = TestClient(server.app)
        res = client.post(
            "/preview3d/impostor",
            files={"mesh": ("live.glb", glb, "model/gltf-binary")},
            data={"quality": "fast", "include_normals": "true"},
        )
        self.assertEqual(res.status_code, 200, res.text)
        self.assertEqual(res.headers["content-type"], "application/x-genie-octa-atlas")
        self.assertTrue(res.content.startswith(b"GOCT"))
        self.assertEqual(res.headers.get("x-genie-preview-grid-size"), "8")

    def test_input_stage_models_modes_and_no_3d_params(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            mgr = RemoteSessionManager(
                db_path=tmp / "remote_sessions.db",
                files_root=tmp / "remote_files",
            )
            snap = mgr.get_snapshot("dev-input")
            fields = {f["id"]: f for f in snap["fields"]}

            # No 3D generation parameters or remote session_mode on Input stage
            for forbidden in ("steps", "octree_resolution", "generate_texture", "session_mode"):
                self.assertNotIn(forbidden, fields)

            # Live desktop models (never hardcoded Hunyuan 2.1/2.0)
            model_labels = [opt["label"] for opt in fields["model"].get("options", [])]
            self.assertNotIn("Hunyuan 2.1", model_labels)
            self.assertNotIn("Hunyuan 2.0", model_labels)
            self.assertIn("flux2-klein-4b", [opt["id"] for opt in fields["model"]["options"]])

            # Tools & View present on Input stage
            self.assertEqual(fields["batch_mode"]["value"], False)
            self.assertEqual(fields["photogrammetry_mode"]["value"], False)
            self.assertEqual(fields["cookie_cutter_mode"]["value"], False)
            self.assertEqual(fields["view_mode"]["value"], "auto")

            # Legacy stale "2.1" model in SQLite normalizes cleanly on read
            conn = mgr._connect()
            try:
                conn.execute(
                    "UPDATE remote_sessions SET settings_json = ? WHERE device_id = ?",
                    (json.dumps({"model": "2.1", "steps": 40, "octree_resolution": 256}), "dev-input"),
                )
                conn.commit()
            finally:
                conn.close()
            normalized = mgr.get_snapshot("dev-input")
            norm_model = next(f for f in normalized["fields"] if f["id"] == "model")
            self.assertNotEqual(norm_model["value"], "2.1")

            # Switching to Advanced photogrammetry updates model options and hides view_mode
            photo_snap = mgr.apply_edit("dev-input", "photogrammetry_mode", True)
            photo_fields = {f["id"]: f for f in photo_snap["fields"]}
            self.assertEqual(photo_fields["photogrammetry_mode"]["value"], True)
            self.assertEqual(photo_fields["batch_mode"]["value"], False)
            self.assertNotIn("view_mode", photo_fields)
            self.assertIn("da3-base", [opt["id"] for opt in photo_fields["model"]["options"]])

            # Clearing photogrammetry restores single-image models and view_mode
            back_snap = mgr.apply_edit("dev-input", "photogrammetry_mode", False)
            back_fields = {f["id"]: f for f in back_snap["fields"]}
            self.assertEqual(back_fields["photogrammetry_mode"]["value"], False)
            self.assertIn("view_mode", back_fields)
            self.assertIn("flux2-klein-4b", [opt["id"] for opt in back_fields["model"]["options"]])


if __name__ == "__main__":
    unittest.main()
