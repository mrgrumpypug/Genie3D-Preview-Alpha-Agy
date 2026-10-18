"""
Verify Hunyuan3D 2.1 pipeline instantiation and model switching.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "Hunyuan3D"))

from genie3d_api import gen_runner

def test_pipeline_loading():
    print("[*] Testing get_pipeline('2.1')...")
    p21 = gen_runner.get_pipeline(model_version="2.1", log_fn=print)
    print(f"[+] Hunyuan3D 2.1 pipeline loaded: {type(p21)}")
    assert p21 is not None, "2.1 pipeline should not be None"

    print("\n[*] Testing model switch to get_pipeline('2.0')...")
    p20 = gen_runner.get_pipeline(model_version="2.0", log_fn=print)
    print(f"[+] Hunyuan3D 2.0 pipeline loaded: {type(p20)}")
    assert p20 is not None, "2.0 pipeline should not be None"

    print("\n[SUCCESS] Model switching and 2.1 pipeline verified successfully!")

if __name__ == "__main__":
    import traceback
    try:
        test_pipeline_loading()
    except Exception as e:
        print(f"\n[FATAL ERROR] {e}", flush=True)
        traceback.print_exc()
        sys.exit(1)
