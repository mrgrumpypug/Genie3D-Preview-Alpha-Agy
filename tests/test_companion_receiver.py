import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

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

    def test_remote_commands(self):
        ping_res = self.client.post("/api/v1/commands", headers=self.auth_headers, json={"action": "ping"})
        self.assertEqual(ping_res.status_code, 200)
        self.assertEqual(ping_res.json()["message"], "pong")

        pause_res = self.client.post("/api/v1/commands", headers=self.auth_headers, json={"action": "pause_job"})
        self.assertEqual(pause_res.status_code, 200)

        invalid_cmd = self.client.post("/api/v1/commands", headers=self.auth_headers, json={"action": "reboot_machine"})
        self.assertEqual(invalid_cmd.status_code, 400)


if __name__ == "__main__":
    unittest.main()
