"""
test_api_reconstruction_view.py — Integration test for /text2image with ReconstructionViewPlanner.
"""

import sys
import os

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from starlette.testclient import TestClient
from genie3d_api.server import app

client = TestClient(app)


def test_text2image_with_auto_3d_view():
    print("=== Testing POST /text2image with automatic 3D view ===")
    data = {
        "prompt": "A modern electric sports car with sleek contours",
        "view_mode": "auto",
        "enable_view_optimizer": "true",
    }
    res = client.post("/text2image", data=data)
    assert res.status_code == 200, f"Error: {res.text}"
    json_data = res.json()

    assert "image_b64" in json_data
    assert "view_plan" in json_data
    vp = json_data["view_plan"]
    assert vp is not None
    assert vp["object_class"] == "vehicle_elongated"
    assert vp["yaw_deg"] == 35.0
    assert vp["pitch_deg"] == 7.0
    print(f"[PASS] /text2image auto 3D view -> class={vp['object_class']}, yaw={vp['yaw_deg']}°")


def test_text2image_with_user_override():
    print("\n=== Testing POST /text2image with explicit user override ===")
    data = {
        "prompt": "A combat robot",
        "view_mode": "side",
        "enable_view_optimizer": "true",
    }
    res = client.post("/text2image", data=data)
    assert res.status_code == 200, f"Error: {res.text}"
    json_data = res.json()

    assert "view_plan" in json_data
    vp = json_data["view_plan"]
    assert vp is not None
    assert vp["user_override"] == "side"
    assert vp["yaw_deg"] == 90.0
    print(f"[PASS] /text2image user override -> override={vp['user_override']}, yaw={vp['yaw_deg']}°")


def test_text2image_with_optimizer_disabled():
    print("\n=== Testing POST /text2image with view optimizer disabled ===")
    data = {
        "prompt": "A vintage pocket compass",
        "enable_view_optimizer": "false",
    }
    res = client.post("/text2image", data=data)
    assert res.status_code == 200, f"Error: {res.text}"
    json_data = res.json()

    assert "image_b64" in json_data
    assert json_data["view_plan"] is None
    print("[PASS] /text2image disabled optimizer -> view_plan is None as expected")


if __name__ == "__main__":
    test_text2image_with_auto_3d_view()
    test_text2image_with_user_override()
    test_text2image_with_optimizer_disabled()
    print("\nAll /text2image Reconstruction View integration tests passed!")
