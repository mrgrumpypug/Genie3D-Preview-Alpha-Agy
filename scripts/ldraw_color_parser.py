import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.backend.generative_assembly.ldraw_color_registry import COLOR_REGISTRY, LDrawColorRegistry

def parse_and_display_colors():
    print(f"Total LDraw Colors Registered: {len(COLOR_REGISTRY.colors)}")
    test_codes = [0, 1, 4, 7, 14, 15, 32, 33, 36, 39, 46, 47, 70, 71, 72]
    print(f"{'Code':<6} | {'Name':<25} | {'Hex':<8} | {'Trans?':<7} | {'Alpha':<6} | {'Rough':<6} | {'Metal':<6}")
    print("-" * 75)
    for c in test_codes:
        info = COLOR_REGISTRY.get_color(c)
        print(f"{info['code']:<6} | {info['name']:<25} | {info['hex']:<8} | {str(info['is_transparent']):<7} | {info['alpha']:<6.2f} | {info['roughness']:<6.2f} | {info['metalness']:<6.2f}")

if __name__ == "__main__":
    parse_and_display_colors()
