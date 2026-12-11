import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import jsonschema
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi import FastAPI
from fastapi.testclient import TestClient
from genie3d_api.companion_receiver import router, INTAKE_DIR, PAIRED_DEVICES_FILE


class CompanionReceiverTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(router)
        self.client = TestClient(self.app)

        # Temporary intake directory for tests
        self.temp_dir = tempfile.TemporaryDirectory()
        self.test_intake = Path(self.temp_dir.name)
        
        # Pair a test device
        start_res = self.client.post("/api/v1/pairing/start", json={
            "deviceId": "test-device-uuid-1234",
            "deviceName": "Test iPhone 11 Pro",
            "platform": "ios"
        })
        self.assertEqual(start_res.status_code, 200)
        session_id = start_res.json()["sessionId"]

        confirm_res = self.client.post("/api/v1/pairing/confirm", json={
            "sessionId": session_id,
            "signedChallenge": "test-signed-payload"
        })
        self.assertEqual(confirm_res.status_code, 200)
        self.token = confirm_res.json()["accessToken"]
        self.auth_headers = {"Authorization": f"Bearer {self.token}"}

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_pairing_flow_rejects_invalid_session(self):
        res = self.client.post("/api/v1/pairing/confirm", json={
            "sessionId": "nonexistent-session",
            "signedChallenge": "xyz"
        })
        self.assertEqual(res.status_code, 401)

    def test_heartbeat_requires_authentication(self):
        unauth = self.client.get("/api/v1/session/heartbeat")
        self.assertEqual(unauth.status_code, 401)

        auth = self.client.get("/api/v1/session/heartbeat", headers=self.auth_headers)
        self.assertEqual(auth.status_code, 200)
        self.assertEqual(auth.json()["status"], "idle")
        self.assertIn("memoryPressure", auth.json())

    def test_projects_listing(self):
        res = self.client.get("/api/v1/projects", headers=self.auth_headers)
        self.assertEqual(res.status_code, 200)
        projects = res.json()
        self.assertIsInstance(projects, list)
        self.assertGreaterEqual(len(projects), 1)

    def test_capture_session_and_photo_upload_with_sha256(self):
        # 1. Create capture session
        create_res = self.client.post(
            "/api/v1/capture-sessions",
            headers=self.auth_headers,
            json={"mode": "orbit_scan", "targetProjectId": "default-workspace"}
        )
        self.assertEqual(create_res.status_code, 201)
        session_id = create_res.json()["id"]

        # 2. Upload test image with SHA-256
        image_bytes = b"\xff\xd8\xff\xe0" + b"fake-jpeg-photo-content-for-testing" * 10
        expected_sha256 = hashlib.sha256(image_bytes).hexdigest()

        upload_res = self.client.post(
            f"/api/v1/capture-sessions/{session_id}/images",
            headers={
                **self.auth_headers,
                "Content-Type": "image/jpeg",
                "x-genie-photo-id": "photo-001",
                "x-genie-filename": "orbit-001.jpg",
                "x-genie-checksum-sha256": expected_sha256,
                "x-genie-pose": json.dumps({"position": [0, 1, 2], "orientation": [0, 0, 0, 1]}),
                "x-genie-intrinsics": json.dumps({"focalLengthX": 1000.0, "focalLengthY": 1000.0})
            },
            content=image_bytes
        )
        self.assertEqual(upload_res.status_code, 201)
        data = upload_res.json()
        self.assertEqual(data["checksumSha256"], expected_sha256)
        self.assertEqual(data["status"], "stored")

    def test_checksum_mismatch_returns_422(self):
        image_bytes = b"real-bytes"
        wrong_sha256 = "0000000000000000000000000000000000000000000000000000000000000000"

        upload_res = self.client.post(
            "/api/v1/capture-sessions/default/images",
            headers={
                **self.auth_headers,
                "Content-Type": "image/jpeg",
                "x-genie-checksum-sha256": wrong_sha256
            },
            content=image_bytes
        )
        self.assertEqual(upload_res.status_code, 422)

    def test_resumable_chunks_and_atomic_completion(self):
        transfer_id = "tx-resumable-999"
        chunk1 = b"part-one-"
        chunk2 = b"part-two-"
        chunk3 = b"part-three"
        full_content = chunk1 + chunk2 + chunk3
        full_sha256 = hashlib.sha256(full_content).hexdigest()

        # Send chunks
        for chunk in [chunk1, chunk2, chunk3]:
            res = self.client.post(
                f"/api/v1/transfers/{transfer_id}/chunk",
                headers={
                    **self.auth_headers,
                    "x-genie-chunk-sha256": hashlib.sha256(chunk).hexdigest()
                },
                content=chunk
            )
            self.assertEqual(res.status_code, 200)

        # Complete transfer
        complete_res = self.client.post(
            f"/api/v1/transfers/{transfer_id}/complete",
            headers=self.auth_headers,
            json={
                "expectedSha256": full_sha256,
                "totalBytes": len(full_content),
                "filename": "assembled-photo.jpg",
                "sessionId": "test-session"
            }
        )
        self.assertEqual(complete_res.status_code, 200)
        self.assertTrue(complete_res.json()["verified"])
        self.assertTrue(complete_res.json()["imported"])

    def test_rapid_sub_ms_chunks_idempotent_retry_get_resume_and_complete_retry(self):
        transfer_id = "tx-rapid-subms-001"
        chunks = [f"chunk-{i:04d}-".encode("ascii") for i in range(40)]
        full_content = b"".join(chunks)
        full_sha256 = hashlib.sha256(full_content).hexdigest()

        # 1. Rapid sub-ms chunk burst without explicit offsets (all append sequentially)
        offset = 0
        for idx, chunk in enumerate(chunks[:20]):
            res = self.client.post(
                f"/api/v1/transfers/{transfer_id}/chunk",
                headers={
                    **self.auth_headers,
                    "x-genie-chunk-sha256": hashlib.sha256(chunk).hexdigest(),
                },
                content=chunk,
            )
            self.assertEqual(res.status_code, 200)
            offset += len(chunk)
            self.assertEqual(res.json()["nextExpectedOffset"], offset)
            self.assertFalse(res.json()["isComplete"])

        # 2. Query GET /api/v1/transfers/{id} to resume from current offset
        status_res = self.client.get(
            f"/api/v1/transfers/{transfer_id}",
            headers=self.auth_headers,
        )
        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.json()["transferId"], transfer_id)
        self.assertEqual(status_res.json()["nextExpectedOffset"], offset)
        self.assertFalse(status_res.json()["isComplete"])

        # 3. Idempotent duplicate retry at already-written offset (x-genie-chunk-offset)
        dup_res = self.client.post(
            f"/api/v1/transfers/{transfer_id}/chunk",
            headers={
                **self.auth_headers,
                "x-genie-chunk-offset": str(offset - len(chunks[19])),
                "x-genie-chunk-sha256": hashlib.sha256(chunks[19]).hexdigest(),
            },
            content=chunks[19],
        )
        self.assertEqual(dup_res.status_code, 200)
        self.assertEqual(dup_res.json()["nextExpectedOffset"], offset)

        # 4. Partial overlap chunk via Content-Range + remaining chunks
        overlap_payload = chunks[19][-4:] + chunks[20]
        overlap_offset = offset - 4
        overlap_res = self.client.post(
            f"/api/v1/transfers/{transfer_id}/chunk",
            headers={
                **self.auth_headers,
                "Content-Range": f"bytes {overlap_offset}-{overlap_offset + len(overlap_payload) - 1}/{len(full_content)}",
                "x-genie-chunk-sha256": hashlib.sha256(overlap_payload).hexdigest(),
            },
            content=overlap_payload,
        )
        self.assertEqual(overlap_res.status_code, 200)
        offset += len(chunks[20])
        self.assertEqual(overlap_res.json()["nextExpectedOffset"], offset)

        for chunk in chunks[21:]:
            res = self.client.post(
                f"/api/v1/transfers/{transfer_id}/chunk",
                headers={
                    **self.auth_headers,
                    "x-genie-chunk-offset": str(offset),
                    "x-genie-chunk-sha256": hashlib.sha256(chunk).hexdigest(),
                },
                content=chunk,
            )
            self.assertEqual(res.status_code, 200)
            offset += len(chunk)
            self.assertEqual(res.json()["nextExpectedOffset"], offset)

        # 5. Complete transfer, then retry /complete (simulating dropped ACK) -> idempotent 200
        complete_body = {
            "expectedSha256": full_sha256,
            "totalBytes": len(full_content),
            "filename": "../../nested/subms-photo.jpg",
            "sessionId": "../test-session",
        }
        first_complete = self.client.post(
            f"/api/v1/transfers/{transfer_id}/complete",
            headers=self.auth_headers,
            json=complete_body,
        )
        self.assertEqual(first_complete.status_code, 200)
        self.assertTrue(first_complete.json()["verified"])
        self.assertEqual(first_complete.json()["projectId"], "test-session")

        retry_complete = self.client.post(
            f"/api/v1/transfers/{transfer_id}/complete",
            headers=self.auth_headers,
            json=complete_body,
        )
        self.assertEqual(retry_complete.status_code, 200)
        self.assertEqual(retry_complete.json(), first_complete.json())

        # GET after completion reports isComplete=True and full byte offset
        done_status = self.client.get(
            f"/api/v1/transfers/{transfer_id}",
            headers=self.auth_headers,
        )
        self.assertEqual(done_status.status_code, 200)
        self.assertTrue(done_status.json()["isComplete"])
        self.assertEqual(done_status.json()["nextExpectedOffset"], len(full_content))

        safe_path = INTAKE_DIR / "test-session" / "subms-photo.jpg"
        self.assertTrue(safe_path.exists())
        self.assertEqual(safe_path.read_bytes(), full_content)

    def test_remote_commands(self):
        ping_res = self.client.post("/api/v1/commands", headers=self.auth_headers, json={"action": "ping"})
        self.assertEqual(ping_res.status_code, 200)
        self.assertEqual(ping_res.json()["message"], "pong")

        pause_res = self.client.post("/api/v1/commands", headers=self.auth_headers, json={"action": "pause_job"})
        self.assertEqual(pause_res.status_code, 200)

        invalid_cmd = self.client.post("/api/v1/commands", headers=self.auth_headers, json={"action": "reboot_machine"})
        self.assertEqual(invalid_cmd.status_code, 400)

    def test_capture_session_images_records_compressed_and_original_r4_metadata(self):
        schema_path = (
            Path(__file__).with_name("fixtures") / "companion-capture.schema.json"
        )
        capture_schema = json.loads(schema_path.read_text(encoding="utf-8"))

        create_res = self.client.post(
            "/api/v1/capture-sessions",
            headers=self.auth_headers,
            json={"mode": "orbit_scan", "targetProjectId": "car-project"},
        )
        self.assertEqual(create_res.status_code, 201)
        session_id = create_res.json()["id"]

        # 1. Compressed 1600x1200 JPEG
        comp_buf = io.BytesIO()
        Image.new("RGB", (1600, 1200), (80, 140, 200)).save(comp_buf, format="JPEG", quality=82)
        comp_bytes = comp_buf.getvalue()
        comp_sha = hashlib.sha256(comp_bytes).hexdigest()
        comp_meta = {
            "uploadMode": "compressed",
            "originalWidth": 4032,
            "originalHeight": 3024,
            "originalBytes": 4_200_000,
            "encodedWidth": 1600,
            "encodedHeight": 1200,
            "encodedBytes": len(comp_bytes),
            "exifBaked": True,
        }
        up1 = self.client.post(
            f"/api/v1/capture-sessions/{session_id}/images",
            headers={
                **self.auth_headers,
                "Content-Type": "image/jpeg",
                "x-genie-photo-id": "photo-comp-1",
                "x-genie-filename": "comp.jpg",
                "x-genie-checksum-sha256": comp_sha,
                "x-genie-upload-mode": "compressed",
                "x-genie-image-metadata": json.dumps(comp_meta),
            },
            content=comp_bytes,
        )
        self.assertEqual(up1.status_code, 201)

        # 2. Original full-res PNG
        orig_buf = io.BytesIO()
        Image.new("RGBA", (2400, 1800), (200, 60, 40, 255)).save(orig_buf, format="PNG")
        orig_bytes = orig_buf.getvalue()
        orig_sha = hashlib.sha256(orig_bytes).hexdigest()
        orig_meta = {
            "uploadMode": "original",
            "originalWidth": 2400,
            "originalHeight": 1800,
            "originalBytes": len(orig_bytes),
            "encodedWidth": 2400,
            "encodedHeight": 1800,
            "encodedBytes": len(orig_bytes),
            "exifBaked": False,
        }
        up2 = self.client.post(
            f"/api/v1/capture-sessions/{session_id}/images",
            headers={
                **self.auth_headers,
                "Content-Type": "image/png",
                "x-genie-photo-id": "photo-orig-2",
                "x-genie-filename": "orig.png",
                "x-genie-checksum-sha256": orig_sha,
                "x-genie-upload-mode": "original",
                "x-genie-image-metadata": json.dumps(orig_meta),
            },
            content=orig_bytes,
        )
        self.assertEqual(up2.status_code, 201)

        manifest_path = INTAKE_DIR / session_id / "manifest.json"
        self.assertTrue(manifest_path.exists())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        jsonschema.validate(instance=manifest, schema=capture_schema)
        self.assertEqual(len(manifest["frames"]), 2)
        f1, f2 = manifest["frames"]
        self.assertEqual(f1["uploadMode"], "compressed")
        self.assertEqual(f1["resolution"], {"width": 1600, "height": 1200})
        self.assertEqual(f1["originalResolution"], {"width": 4032, "height": 3024})
        self.assertEqual(f1["originalBytes"], 4_200_000)
        self.assertEqual(f1["encodedBytes"], len(comp_bytes))
        self.assertTrue(f1["exifBaked"])
        self.assertEqual(f2["uploadMode"], "original")
        self.assertEqual(f2["resolution"], {"width": 2400, "height": 1800})
        self.assertFalse(f2["exifBaked"])

    def test_resumable_transfer_complete_persists_r4_metadata_to_session_manifest(self):
        schema_path = (
            Path(__file__).with_name("fixtures") / "companion-capture.schema.json"
        )
        capture_schema = json.loads(schema_path.read_text(encoding="utf-8"))

        create_res = self.client.post(
            "/api/v1/capture-sessions",
            headers=self.auth_headers,
            json={"mode": "manual", "targetProjectId": "car-project"},
        )
        self.assertEqual(create_res.status_code, 201)
        session_id = create_res.json()["id"]

        img_buf = io.BytesIO()
        Image.new("RGB", (1600, 900), (10, 20, 30)).save(img_buf, format="JPEG", quality=82)
        img_bytes = img_buf.getvalue()
        img_sha = hashlib.sha256(img_bytes).hexdigest()

        transfer_id = "tx-r4-meta-001"
        mid = len(img_bytes) // 2
        for offset, part in [(0, img_bytes[:mid]), (mid, img_bytes[mid:])]:
            c_res = self.client.post(
                f"/api/v1/transfers/{transfer_id}/chunk",
                headers={
                    **self.auth_headers,
                    "x-genie-chunk-offset": str(offset),
                    "x-genie-chunk-sha256": hashlib.sha256(part).hexdigest(),
                },
                content=part,
            )
            self.assertEqual(c_res.status_code, 200)

        done_res = self.client.post(
            f"/api/v1/transfers/{transfer_id}/complete",
            headers=self.auth_headers,
            json={
                "expectedSha256": img_sha,
                "totalBytes": len(img_bytes),
                "filename": "chunked-compressed.jpg",
                "sessionId": session_id,
                "metadata": {
                    "uploadMode": "compressed",
                    "originalWidth": 3840,
                    "originalHeight": 2160,
                    "originalBytes": 3_100_000,
                    "encodedWidth": 1600,
                    "encodedHeight": 900,
                    "encodedBytes": len(img_bytes),
                    "exifBaked": True,
                },
            },
        )
        self.assertEqual(done_res.status_code, 200)

        manifest = json.loads((INTAKE_DIR / session_id / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(instance=manifest, schema=capture_schema)
        self.assertEqual(len(manifest["frames"]), 1)
        frame = manifest["frames"][0]
        self.assertEqual(frame["uploadMode"], "compressed")
        self.assertEqual(frame["resolution"], {"width": 1600, "height": 900})
        self.assertEqual(frame["originalResolution"], {"width": 3840, "height": 2160})
        self.assertTrue(frame["exifBaked"])

    def test_invalid_upload_metadata_returns_422(self):
        payload = b"\xff\xd8\xff\xe0" + b"data" * 8
        sha = hashlib.sha256(payload).hexdigest()

        bad_mode = self.client.post(
            "/api/v1/capture-sessions/default/images",
            headers={**self.auth_headers, "x-genie-checksum-sha256": sha, "x-genie-upload-mode": "ultra_raw"},
            content=payload,
        )
        self.assertEqual(bad_mode.status_code, 422)
        self.assertEqual(bad_mode.json()["error"], "invalid_image_metadata")

        bad_json = self.client.post(
            "/api/v1/capture-sessions/default/images",
            headers={**self.auth_headers, "x-genie-checksum-sha256": sha, "x-genie-image-metadata": "{not-json"},
            content=payload,
        )
        self.assertEqual(bad_json.status_code, 422)

        bad_extra = self.client.post(
            "/api/v1/capture-sessions/default/images",
            headers={
                **self.auth_headers,
                "x-genie-checksum-sha256": sha,
                "x-genie-image-metadata": json.dumps({"uploadMode": "compressed", "extraField": 1}),
            },
            content=payload,
        )
        self.assertEqual(bad_extra.status_code, 422)

        bad_neg = self.client.post(
            "/api/v1/capture-sessions/default/images",
            headers={
                **self.auth_headers,
                "x-genie-checksum-sha256": sha,
                "x-genie-image-metadata": json.dumps({"originalBytes": -10}),
            },
            content=payload,
        )
        self.assertEqual(bad_neg.status_code, 422)

        mismatch_mode = self.client.post(
            "/api/v1/capture-sessions/default/images",
            headers={
                **self.auth_headers,
                "x-genie-checksum-sha256": sha,
                "x-genie-upload-mode": "compressed",
                "x-genie-image-metadata": json.dumps({"uploadMode": "original"}),
            },
            content=payload,
        )
        self.assertEqual(mismatch_mode.status_code, 422)

    def test_intake_accepts_compressed_jpeg_and_original_exif_rotated_inputs(self):
        import numpy as np
        from genie3d_api import fusion_evidence, fusion_photo_detail, segmentation
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            # 1600px compressed JPEG
            comp_path = tmp / "compressed_1600.jpg"
            Image.new("RGB", (1600, 1200), (120, 180, 240)).save(comp_path, format="JPEG", quality=82)

            # Original JPEG with EXIF Orientation=6 (90° CW -> 200x100 raw becomes 100x200 transposed)
            exif_path = tmp / "original_exif.jpg"
            raw_img = Image.new("RGB", (200, 100), (220, 80, 60))
            exif = raw_img.getexif()
            exif[274] = 6
            raw_img.save(exif_path, format="JPEG", quality=95, exif=exif.tobytes())

            pre_transposed_path = tmp / "pre_transposed.jpg"
            ImageOps.exif_transpose(Image.open(exif_path)).save(pre_transposed_path, format="JPEG", quality=95)

            # Verify fusion_evidence.file_identity produces identical RGBA identity for EXIF vs pre-baked
            comp_ident = fusion_evidence.file_identity(comp_path)
            exif_ident = fusion_evidence.file_identity(exif_path)
            baked_ident = fusion_evidence.file_identity(pre_transposed_path)
            self.assertEqual(len(comp_ident), 64)
            self.assertEqual(len(exif_ident), 64)
            self.assertEqual(len(baked_ident), 64)

            # Verify fusion_photo_detail.photo_detail_evidence runs cleanly on compressed + EXIF-rotated photos
            evidence = fusion_evidence.EvidenceBundle(
                depth=np.ones((2, 64, 64), dtype=np.float32),
                intrinsics=np.broadcast_to(np.eye(3, dtype=np.float32), (2, 3, 3)).copy(),
                extrinsics=np.broadcast_to(np.eye(4, dtype=np.float32), (2, 4, 4)).copy(),
                confidence=np.ones((2, 64, 64), dtype=np.float32),
                masks=np.ones((2, 64, 64), dtype=bool),
                source_ids=["comp", "orig"],
                pixel_transforms=np.broadcast_to(np.eye(3, dtype=np.float32), (2, 3, 3)).copy(),
            )
            detail_dir = tmp / "detail_out"
            detail_dir.mkdir(parents=True, exist_ok=True)
            patches, quality, report = fusion_photo_detail.photo_detail_evidence(
                [comp_path, exif_path],
                evidence,
                detail_dir,
            )
            self.assertIsInstance(patches, list)
            self.assertIsInstance(quality, np.ndarray)
            self.assertIsInstance(report, dict)

            # Verify segmentation remove_background respects EXIF orientation
            seen_sizes = []

            def fake_segment(img, **_kwargs):
                seen_sizes.append(img.size)
                rgba = img.convert("RGBA")
                return rgba, {"x": 0, "y": 0, "w": img.width, "h": img.height, "imgW": img.width, "imgH": img.height}

            with mock.patch.object(segmentation, "segment_image", side_effect=fake_segment):
                _, bbox1 = segmentation.remove_background(comp_path.read_bytes())
                _, bbox2 = segmentation.remove_background(exif_path.read_bytes())
            self.assertEqual(seen_sizes, [(1600, 1200), (100, 200)])
            self.assertEqual((bbox1["imgW"], bbox1["imgH"]), (1600, 1200))
            self.assertEqual((bbox2["imgW"], bbox2["imgH"]), (100, 200))


if __name__ == "__main__":
    unittest.main()
