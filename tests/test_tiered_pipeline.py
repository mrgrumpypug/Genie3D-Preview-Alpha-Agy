"""
test_tiered_pipeline.py — Unit & Integration Test Suite for Genie3D Tiered Ingestion Engine.
"""

import sys
import os
import time
import numpy as np
from PIL import Image

# Ensure project root is in sys.path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from genie3d_api.segmentation import (
    compute_tier0_heuristics,
    run_tier1_proposal,
    run_tier2_and_3,
    release_gpu_memory,
)


def test_tier0_alpha_detection():
    print("=== Testing Tier 0 Alpha Detection ===")
    # Create 200x200 RGBA image with transparent background and 60x80 solid box in center
    img = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    for y in range(60, 140):
        for x in range(70, 130):
            img.putpixel((x, y), (255, 100, 50, 255))

    t0 = time.perf_counter()
    res = compute_tier0_heuristics(img)
    t_elapsed = (time.perf_counter() - t0) * 1000.0

    print(f"Result: {res}, Time: {t_elapsed:.2f} ms")
    assert res["method"] == "alpha_scan"
    bbox = res["bbox"]
    assert bbox[0] <= 70 and bbox[1] <= 60
    assert bbox[2] >= 130 and bbox[3] >= 140
    assert res["elapsed_ms"] < 25.0
    print("[PASS] Tier 0 Alpha Detection")


def test_tier0_studio_color_delta():
    print("\n=== Testing Tier 0 Studio Color-Delta ===")
    # Create 300x300 RGB image with white studio backdrop (245, 245, 245)
    # and a dark colored subject in the center (50, 50, 200)
    img = Image.new("RGB", (300, 300), (245, 245, 245))
    for y in range(80, 220):
        for x in range(90, 210):
            img.putpixel((x, y), (50, 50, 200))

    # Warm-up call
    compute_tier0_heuristics(img)

    t0 = time.perf_counter()
    res = compute_tier0_heuristics(img)
    t_elapsed = (time.perf_counter() - t0) * 1000.0

    print(f"Result: {res}, Warm Time: {t_elapsed:.2f} ms")
    assert res["method"] == "studio_color_delta"
    bbox = res["bbox"]
    assert bbox[0] <= 90 and bbox[1] <= 80
    assert bbox[2] >= 210 and bbox[3] >= 220
    assert res["elapsed_ms"] < 25.0
    print("[PASS] Tier 0 Studio Color-Delta")


def test_tier1_proposal():
    print("\n=== Testing Tier 1 Fast Salient Proposal ===")
    test_img_path = os.path.join(ROOT_DIR, "_test_clean_pikachu.png")
    if not os.path.exists(test_img_path):
        test_img_path = os.path.join(ROOT_DIR, "dummy_input.png")

    img = Image.open(test_img_path).convert("RGB")
    t0 = time.perf_counter()
    res = run_tier1_proposal(img, target_size=256, engine_preference="studio_delta")
    t_elapsed = (time.perf_counter() - t0) * 1000.0

    print(f"Tier 1 Proposal Result: bbox={res['bbox']}, score={res['score']}, elapsed={res['elapsed_ms']} ms")
    assert res["tier"] == 1
    assert len(res["bbox"]) == 4
    assert res["bbox"][2] > res["bbox"][0]
    assert res["bbox"][3] > res["bbox"][1]
    assert "rgba_b64" in res and len(res["rgba_b64"]) > 100
    print("[PASS] Tier 1 Fast Salient Proposal")


def test_tier2_and_3_plinth_guard():
    print("\n=== Testing Tier 2 & Tier 3 Plinth Clipping Guard ===")
    test_img_path = os.path.join(ROOT_DIR, "_test_clean_pikachu.png")
    if not os.path.exists(test_img_path):
        test_img_path = os.path.join(ROOT_DIR, "dummy_input.png")

    img = Image.open(test_img_path).convert("RGB")
    w, h = img.size

    # Artificially clamp Tier 1 bbox so bottom contacts subject (simulating clipped plinth)
    simulated_tier1_bbox = [int(w * 0.2), int(h * 0.1), int(w * 0.8), int(h * 0.5)]

    res = run_tier2_and_3(
        img,
        tier1_bbox=simulated_tier1_bbox,
        target_engine="studio_delta",  # Use studio delta for deterministic quick test
        context_margin=0.10,
    )

    print(f"Tier 2 & 3 Result: quality_gates={res['quality_gates']}, elapsed={res['elapsed_ms']} ms")
    assert res["tier"] == 2
    assert "quality_gates" in res
    assert "rgba_b64" in res
    assert "bbox" in res
    print("[PASS] Tier 2 & Tier 3 Plinth Guard")


if __name__ == "__main__":
    test_tier0_alpha_detection()
    test_tier0_studio_color_delta()
    test_tier1_proposal()
    test_tier2_and_3_plinth_guard()
    print("\nALL TIERED SEGMENTATION TESTS PASSED SUCCESSFULLY!")
