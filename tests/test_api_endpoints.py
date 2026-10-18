"""
test_api_endpoints.py — Integration test for new tiered segmentation endpoints in genie3d_api.server.
"""

import sys
import os
import io
from PIL import Image

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from starlette.testclient import TestClient
from genie3d_api.server import app

client = TestClient(app)


def test_pipeline_prewarm_endpoint():
    print("=== Testing POST /pipeline/prewarm ===")
    res = client.post("/pipeline/prewarm")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    print(f"[PASS] /pipeline/prewarm -> {data}")


def test_tier1_proposal_endpoint():
    print("\n=== Testing POST /segment/tier1_proposal ===")
    test_img_path = os.path.join(ROOT_DIR, "_test_clean_pikachu.png")
    if not os.path.exists(test_img_path):
        test_img_path = os.path.join(ROOT_DIR, "dummy_input.png")

    with open(test_img_path, "rb") as f:
        files = {"image": ("test.png", f, "image/png")}
        data = {"target_size": "256", "engine_preference": "studio_delta"}
        res = client.post("/segment/tier1_proposal", files=files, data=data)

    assert res.status_code == 200, f"Error: {res.text}"
    json_data = res.json()
    assert json_data["tier"] == 1
    assert "bbox" in json_data
    assert "rgba_b64" in json_data
    print(f"[PASS] /segment/tier1_proposal -> bbox={json_data['bbox']}, elapsed={json_data['elapsed_ms']}ms")


def test_tier2_cropped_endpoint():
    print("\n=== Testing POST /segment/tier2_cropped ===")
    test_img_path = os.path.join(ROOT_DIR, "_test_clean_pikachu.png")
    if not os.path.exists(test_img_path):
        test_img_path = os.path.join(ROOT_DIR, "dummy_input.png")

    with open(test_img_path, "rb") as f:
        files = {"image": ("test.png", f, "image/png")}
        data = {
            "bbox": "[50, 50, 450, 450]",
            "target_engine": "studio_delta",
            "context_margin": "0.10",
            "fill_cavities": "true",
            "strip_shadows": "true",
            "smooth_boundaries": "true",
        }
        res = client.post("/segment/tier2_cropped", files=files, data=data)

    assert res.status_code == 200, f"Error: {res.text}"
    json_data = res.json()
    assert json_data["tier"] == 2
    assert "quality_gates" in json_data
    assert "rgba_b64" in json_data
    assert "bbox" in json_data
    print(f"[PASS] /segment/tier2_cropped -> quality_gates={json_data['quality_gates']}, elapsed={json_data['elapsed_ms']}ms")


if __name__ == "__main__":
    test_pipeline_prewarm_endpoint()
    test_tier1_proposal_endpoint()
    test_tier2_cropped_endpoint()
    print("\nALL FASTAPI ENDPOINT INTEGRATION TESTS PASSED!")
