import hashlib
import io
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import jsonschema
import numpy as np
import pygltflib
import trimesh
from PIL import Image
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from genie3d_api import companion_receiver
from genie3d_api.preview_3d import (
    PREVIEW_MAX_BYTES,
    PREVIEW_TARGET_BYTES,
    generate_preview_3d,
)
from genie3d_api.project_service import ProjectService


def _make_high_poly_glb(subdivisions: int = 6) -> bytes:
    sphere = trimesh.creation.icosphere(subdivisions=subdivisions, radius=1.0)
    assert len(sphere.faces) > 25_000
    return sphere.export(file_type="glb")


def _make_textured_glb(tex_size: int = 2048, subdivisions: int = 4) -> bytes:
    sphere = trimesh.creation.icosphere(subdivisions=subdivisions, radius=1.0)
    verts = np.asarray(sphere.vertices)
    u = 0.5 + np.arctan2(verts[:, 2], verts[:, 0]) / (2.0 * np.pi)
    v = 0.5 - np.arcsin(np.clip(verts[:, 1], -1.0, 1.0)) / np.pi
    uv = np.column_stack([u, v])

    rng = np.random.default_rng(42)
    pixels = rng.integers(0, 255, size=(tex_size, tex_size, 3), dtype=np.uint8)
    tex_img = Image.fromarray(pixels, mode="RGB")

    material = trimesh.visual.material.PBRMaterial(
        baseColorTexture=tex_img,
        metallicFactor=0.1,
        roughnessFactor=0.8,
    )
    sphere.visual = trimesh.visual.TextureVisuals(uv=uv, material=material)
    return sphere.export(file_type="glb")


def _make_glb_from_json(payload: dict) -> bytes:
    json_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    pad = (-len(json_bytes)) % 4
    json_chunk = json_bytes + b" " * pad
    total_len = 12 + 8 + len(json_chunk)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    chunk_hdr = struct.pack("<II", len(json_chunk), 0x4E4F534A)
    return header + chunk_hdr + json_chunk


def _make_oob_accessor_glb() -> bytes:
    return _make_glb_from_json({
        "asset": {"version": "2.0"},
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "accessors": [{"bufferView": 99, "componentType": 5126, "count": 3, "type": "VEC3"}],
        "bufferViews": [],
        "buffers": [{"byteLength": 0}],
    })


def _make_empty_gltf_glb() -> bytes:
    return b"glTF\x02\x00\x00\x00\x20\x00\x00\x00\x04\x00\x00\x00JSON{}"


def _make_corrupt_image_glb(pad_bytes: int = 0) -> bytes:
    base_glb = _make_textured_glb(tex_size=64, subdivisions=1)
    gltf = pygltflib.GLTF2.load_from_bytes(base_glb)
    blob = bytearray(gltf.binary_blob() or b"")
    corrupt_payload = b"not-a-png-12" + (b"\x00" * max(0, pad_bytes))
    while len(blob) % 4 != 0:
        blob.append(0)
    offset = len(blob)
    blob.extend(corrupt_payload)
    while len(blob) % 4 != 0:
        blob.append(0)
    bv = gltf.bufferViews[gltf.images[0].bufferView]
    bv.byteOffset = offset
    bv.byteLength = len(corrupt_payload)
    gltf.buffers[0].byteLength = len(blob)
    gltf.set_binary_blob(bytes(blob))
    return b"".join(gltf.save_to_bytes())


class Preview3DTests(unittest.TestCase):
    def test_decimates_high_poly_mesh_below_20k_and_caches_by_sha256(self):
        raw_glb = _make_high_poly_glb(subdivisions=6)  # 81,920 faces
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir) / "cache"
            first = generate_preview_3d(
                raw_glb,
                cache_dir=cache_dir,
                preview_id="mesh-highpoly",
                revision=2,
            )
            self.assertFalse(first["cached"])
            self.assertEqual(first["id"], "mesh-highpoly")
            self.assertEqual(first["revision"], 2)
            self.assertEqual(first["format"], "glb")
            self.assertLessEqual(first["triangles"], 20_000)
            self.assertGreater(first["triangles"], 100)
            self.assertLessEqual(first["size"], PREVIEW_TARGET_BYTES)
            self.assertLessEqual(first["size"], PREVIEW_MAX_BYTES)
            self.assertEqual(first["sha256"], hashlib.sha256(first["bytes"]).hexdigest())
            self.assertTrue(Path(first["path"]).is_file())

            reloaded = trimesh.load(io.BytesIO(first["bytes"]), file_type="glb", force="mesh")
            self.assertLessEqual(len(reloaded.faces), 20_000)

            second = generate_preview_3d(
                raw_glb,
                cache_dir=cache_dir,
                preview_id="mesh-highpoly",
                revision=3,
            )
            self.assertTrue(second["cached"])
            self.assertEqual(second["sha256"], first["sha256"])
            self.assertEqual(second["revision"], 3)
            self.assertEqual(second["bytes"], first["bytes"])

    def test_downscales_2048px_textured_glb_under_size_budget(self):
        raw_glb = _make_textured_glb(tex_size=2048, subdivisions=5)  # 20,480 faces + noisy 2048x2048 PNG
        self.assertGreater(len(raw_glb), PREVIEW_MAX_BYTES)
        with tempfile.TemporaryDirectory() as tmpdir:
            cache_dir = Path(tmpdir) / "cache"
            res = generate_preview_3d(
                raw_glb,
                cache_dir=cache_dir,
                preview_id="mesh-textured",
                revision=1,
            )
            self.assertLessEqual(res["size"], PREVIEW_TARGET_BYTES)
            self.assertLessEqual(res["size"], PREVIEW_MAX_BYTES)
            self.assertLessEqual(res["triangles"], 20_000)
            self.assertLessEqual(res.get("maxEdgePx", 0), 1024)

            gltf = pygltflib.GLTF2.load_from_bytes(res["bytes"])
            self.assertGreaterEqual(len(gltf.images), 1)
            blob = gltf.binary_blob() or b""
            for img in gltf.images:
                bv = gltf.bufferViews[img.bufferView]
                img_bytes = blob[bv.byteOffset : bv.byteOffset + bv.byteLength]
                with Image.open(io.BytesIO(img_bytes)) as pil_img:
                    self.assertLessEqual(max(pil_img.size), 1024)

            reloaded = trimesh.load(io.BytesIO(res["bytes"]), file_type="glb", force="mesh")
            self.assertTrue(hasattr(reloaded.visual, "uv") and reloaded.visual.uv is not None)

    def test_endpoints_preview3d_metadata_binary_and_projects_listing(self):
        app = FastAPI()
        app.include_router(companion_receiver.router)
        client = TestClient(app)

        start = client.post(
            "/api/v1/pairing/start",
            json={"deviceId": "preview-test-dev", "deviceName": "iPhone Test", "platform": "ios"},
        ).json()
        token = client.post(
            "/api/v1/pairing/confirm",
            json={"sessionId": start["sessionId"], "signedChallenge": "ok"},
        ).json()["accessToken"]
        headers = {"Authorization": f"Bearer {token}"}

        schema_path = (
            Path(__file__).resolve().parents[1]
            / "Genie3D-Companion"
            / "packages"
            / "protocol"
            / "schemas"
            / "workspace.schema.json"
        )
        workspace_schema = json.loads(schema_path.read_text(encoding="utf-8"))
        preview_meta_schema = {
            "$schema": workspace_schema["$schema"],
            "$defs": workspace_schema["$defs"],
            "$ref": "#/$defs/Preview3DMetadata",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            proj_dir = tmp_path / "projects"
            proj_dir.mkdir(parents=True, exist_ok=True)
            cache_dir = tmp_path / "cache"

            # Build thumbnail source image (with alpha) and high-poly textured GLB
            src_img = Image.new("RGBA", (320, 240), (40, 120, 220, 255))
            src_buf = io.BytesIO()
            src_img.save(src_buf, format="PNG")
            src_bytes = src_buf.getvalue()

            mask_img = Image.new("RGBA", (320, 240), (255, 255, 255, 255))
            mask_buf = io.BytesIO()
            mask_img.save(mask_buf, format="PNG")
            mask_bytes = mask_buf.getvalue()

            mesh_bytes = _make_high_poly_glb(subdivisions=6)  # 81,920 faces -> decimated <= 20k

            project_file = proj_dir / "companion-car.genie3d"
            ProjectService.save_project(
                destination_path=str(project_file),
                project_state={
                    "name": "Companion Car",
                    "uuid": "car-uuid-001",
                    "revision": 4,
                    "active_mesh_id": "mesh_01",
                    "multi_sources": [
                        {"filename": "front.jpg"},
                        {"filename": "side.jpg"},
                        {"filename": "rear.jpg"},
                    ],
                },
                source_image_bytes=src_bytes,
                mask_image_bytes=mask_bytes,
                mesh_glb_bytes=mesh_bytes,
                multi_image_bytes_list=[src_bytes, src_bytes, src_bytes],
                multi_image_filenames=["front.jpg", "side.jpg", "rear.jpg"],
            )

            # Project without mesh to test 404 ErrorModel on preview3d
            no_mesh_file = proj_dir / "concept-only.genie3d"
            ProjectService.save_project(
                destination_path=str(no_mesh_file),
                project_state={"name": "Concept Only", "uuid": "concept-uuid-002"},
                source_image_bytes=src_bytes,
                mask_image_bytes=mask_bytes,
            )

            with (
                mock.patch.object(companion_receiver, "_projects_dirs", return_value=[proj_dir]),
                mock.patch("genie3d_api.preview_3d.DEFAULT_CACHE_DIR", cache_dir),
            ):
                # 1. Projects list
                list_res = client.get("/api/v1/projects", headers=headers)
                self.assertEqual(list_res.status_code, 200)
                items = list_res.json()
                car = next(p for p in items if p["id"] == "car-uuid-001")
                self.assertEqual(car["name"], "Companion Car")
                self.assertEqual(car["photoCount"], 3)
                self.assertEqual(car["mode"], "multi-photo")
                self.assertEqual(car["stage"], "Result")
                self.assertTrue(car["hasPreview3d"])
                self.assertEqual(car["thumbnailUrl"], "/api/v1/projects/car-uuid-001/thumbnail")

                # 2. Thumbnail endpoint
                thumb_res = client.get(car["thumbnailUrl"], headers=headers)
                self.assertEqual(thumb_res.status_code, 200)
                self.assertEqual(thumb_res.headers["content-type"], "image/png")
                with Image.open(io.BytesIO(thumb_res.content)) as thumb_pil:
                    self.assertGreater(thumb_pil.width, 0)

                # 3. Preview3D metadata endpoint + JSON Schema validation
                meta_res = client.get("/api/v1/projects/car-uuid-001/preview3d/metadata", headers=headers)
                self.assertEqual(meta_res.status_code, 200)
                meta_json = meta_res.json()
                jsonschema.validate(instance=meta_json, schema=preview_meta_schema)
                self.assertLessEqual(meta_json["triangles"], 20_000)
                self.assertLessEqual(meta_json["size"], PREVIEW_MAX_BYTES)
                self.assertEqual(meta_json["revision"], 4)

                # 4. Preview3D binary endpoint + ETag/SHA-256 verification
                bin_res = client.get("/api/v1/projects/car-uuid-001/preview3d", headers=headers)
                self.assertEqual(bin_res.status_code, 200)
                self.assertEqual(bin_res.headers["content-type"], "model/gltf-binary")
                actual_sha = hashlib.sha256(bin_res.content).hexdigest()
                self.assertEqual(actual_sha, meta_json["sha256"])
                self.assertEqual(bin_res.headers.get("x-genie-preview-sha256"), actual_sha)
                self.assertEqual(bin_res.headers.get("etag"), f'"{actual_sha}"')

                # 5. Missing project -> 404 ErrorModel
                missing_res = client.get("/api/v1/projects/does-not-exist/preview3d", headers=headers)
                self.assertEqual(missing_res.status_code, 404)
                self.assertIn("error", missing_res.json())
                self.assertIn("message", missing_res.json())

                # 6. Project with no mesh -> 404 ErrorModel
                nomesh_res = client.get("/api/v1/projects/concept-uuid-002/preview3d/metadata", headers=headers)
                self.assertEqual(nomesh_res.status_code, 404)
                self.assertEqual(nomesh_res.json()["error"], "preview_not_found")

    def test_server_live_preview3d_endpoint_returns_compact_glb(self):
        import asyncio
        from fastapi import UploadFile
        from genie3d_api.server import build_live_preview_3d

        raw_glb = _make_textured_glb(tex_size=2048, subdivisions=4)
        upload = UploadFile(filename="live.glb", file=io.BytesIO(raw_glb))
        resp = asyncio.run(build_live_preview_3d(mesh=upload, max_faces=20000, max_edge_px=1024))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.media_type, "model/gltf-binary")
        self.assertLessEqual(len(resp.body), PREVIEW_MAX_BYTES)
        self.assertEqual(resp.headers["x-genie-preview-sha256"], hashlib.sha256(resp.body).hexdigest())

    def test_rejects_malformed_empty_and_corrupt_image_glbs_with_value_error_and_422(self):
        from genie3d_api.server import app as server_app

        malformed_cases = {
            "oob_accessor": _make_oob_accessor_glb(),
            "empty_gltf": _make_empty_gltf_glb(),
            "corrupt_img_small": _make_corrupt_image_glb(pad_bytes=0),
            "corrupt_img_large": _make_corrupt_image_glb(pad_bytes=PREVIEW_TARGET_BYTES + 65_536),
        }
        self.assertLessEqual(len(malformed_cases["corrupt_img_small"]), PREVIEW_TARGET_BYTES)
        self.assertGreater(len(malformed_cases["corrupt_img_large"]), PREVIEW_TARGET_BYTES)

        receiver_app = FastAPI()
        receiver_app.include_router(companion_receiver.router)
        receiver_client = TestClient(receiver_app)
        server_client = TestClient(server_app)

        start = receiver_client.post(
            "/api/v1/pairing/start",
            json={"deviceId": "malformed-test-dev", "deviceName": "iPhone Test", "platform": "ios"},
        ).json()
        token = receiver_client.post(
            "/api/v1/pairing/confirm",
            json={"sessionId": start["sessionId"], "signedChallenge": "ok"},
        ).json()["accessToken"]
        headers = {"Authorization": f"Bearer {token}"}

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            proj_dir = tmp_path / "projects"
            proj_dir.mkdir(parents=True, exist_ok=True)
            cache_dir = tmp_path / "cache"

            src_buf = io.BytesIO()
            Image.new("RGBA", (64, 64), (20, 40, 80, 255)).save(src_buf, format="PNG")
            src_bytes = src_buf.getvalue()

            for name, bad_glb in malformed_cases.items():
                with self.subTest(case=name):
                    with self.assertRaises(ValueError):
                        generate_preview_3d(bad_glb, cache_dir=cache_dir, preview_id=name)

                    srv_res = server_client.post(
                        "/preview3d",
                        files={"mesh": (f"{name}.glb", bad_glb, "model/gltf-binary")},
                    )
                    self.assertEqual(srv_res.status_code, 422, srv_res.text)

                    proj_id = f"bad-{name}"
                    ProjectService.save_project(
                        destination_path=str(proj_dir / f"{proj_id}.genie3d"),
                        project_state={"name": proj_id, "uuid": proj_id, "revision": 1},
                        source_image_bytes=src_bytes,
                        mask_image_bytes=src_bytes,
                        mesh_glb_bytes=bad_glb,
                    )

                    with (
                        mock.patch.object(companion_receiver, "_projects_dirs", return_value=[proj_dir]),
                        mock.patch("genie3d_api.preview_3d.DEFAULT_CACHE_DIR", cache_dir),
                    ):
                        bin_res = receiver_client.get(f"/api/v1/projects/{proj_id}/preview3d", headers=headers)
                        self.assertEqual(bin_res.status_code, 422, bin_res.text)
                        self.assertEqual(bin_res.json()["error"], "preview_generation_failed")

                        meta_res = receiver_client.get(f"/api/v1/projects/{proj_id}/preview3d/metadata", headers=headers)
                        self.assertEqual(meta_res.status_code, 422, meta_res.text)
                        self.assertEqual(meta_res.json()["error"], "preview_generation_failed")

            # Non-numeric revision in project.json safely defaults to 0 instead of raising ValueError
            valid_glb = _make_textured_glb(tex_size=64, subdivisions=1)
            ProjectService.save_project(
                destination_path=str(proj_dir / "non-numeric-rev.genie3d"),
                project_state={"name": "Weird Rev", "uuid": "weird-rev-01", "revision": "invalid-rev"},
                source_image_bytes=src_bytes,
                mask_image_bytes=src_bytes,
                mesh_glb_bytes=valid_glb,
            )
            with (
                mock.patch.object(companion_receiver, "_projects_dirs", return_value=[proj_dir]),
                mock.patch("genie3d_api.preview_3d.DEFAULT_CACHE_DIR", cache_dir),
            ):
                meta_res = receiver_client.get("/api/v1/projects/weird-rev-01/preview3d/metadata", headers=headers)
                self.assertEqual(meta_res.status_code, 200, meta_res.text)
                self.assertEqual(meta_res.json()["revision"], 0)


if __name__ == "__main__":
    unittest.main()
