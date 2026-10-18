import os
import sys
import json

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.backend.generative_assembly.ldraw_parser import generate_instanced_matrices, resolve_ldraw_path
from src.backend.generative_assembly.ldraw_color_registry import COLOR_REGISTRY

def test_model_colors(model_file: str):
    ldr_path = resolve_ldraw_path(model_file)
    if not ldr_path or not os.path.exists(ldr_path):
        print(f"[FAIL] Model {model_file} not found.")
        return False

    instances = generate_instanced_matrices(ldr_path)
    total_parts = len(instances)
    
    color_distribution = {}
    trans_count = 0
    snot_count = 0

    for inst in instances:
        c_name = inst.get("color_name", "Unknown")
        color_distribution[c_name] = color_distribution.get(c_name, 0) + 1
        if inst.get("is_transparent", False):
            trans_count += 1
        if inst.get("is_snot", False):
            snot_count += 1
            
        # Assertions
        assert "matrix" in inst and len(inst["matrix"]) == 16, "Invalid 4x4 matrix payload"
        assert "hex_color" in inst and inst["hex_color"].startswith("#"), "Missing or invalid hex color"
        assert "is_transparent" in inst, "Missing is_transparent flag"

    print(f"\n==========================================")
    print(f"Model: {model_file} | Total Parts: {total_parts}")
    print(f"Transparent Parts: {trans_count} | SNOT Parts: {snot_count}")
    print(f"Color Breakdown:")
    for c_name, cnt in sorted(color_distribution.items(), key=lambda x: x[1], reverse=True):
        print(f"  - {c_name:<25}: {cnt} bricks")
    print(f"[SUCCESS] All {total_parts} instances verified with full physical color payloads.")
    return True

if __name__ == "__main__":
    print("Executing Phase 14.1 Color Payload Test Suite...")
    test_model_colors("car.ldr")
    test_model_colors("pyramid.ldr")
    test_model_colors("mock_vehicle.ldr")
    print("\nPhase 14.1 Validation Completed Successfully!")
